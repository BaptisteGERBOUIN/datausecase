import argparse
import json
import logging
import os
from datetime import datetime, timezone

import pymongo
from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, StringType, StructField, StructType, TimestampType

import rules
from catalog import DATASETS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("lakehouse")

LAKE = os.environ.get("LAKE_PATH", "s3a://lake")
EVENT_TOPICS = "orders.events,payments.events,stock.events,logistics.movements,clickstream"
DATABASE_TABLES = {
    "orders": "orders.orders",
    "order_items": "orders.order_items",
    "customers": "orders.customers",
    "payments": "payments.payments",
    "stock": "inventory.stock",
    "warehouses": "inventory.warehouses",
}
CATALOG_SCHEMA = StructType(
    [
        StructField("product_id", IntegerType()),
        StructField("name", StringType()),
        StructField("category", StringType()),
        StructField("price_cents", IntegerType()),
        StructField("status", StringType()),
        StructField("attributes", StringType()),
    ]
)
REPORT_SCHEMA = StructType(
    [
        StructField("run_at", TimestampType()),
        StructField("dataset", StringType()),
        StructField("total", IntegerType()),
        StructField("valid", IntegerType()),
        StructField("rejected", IntegerType()),
    ]
)


def build_session():
    return (
        SparkSession.builder.appName("market-lakehouse")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.hadoop.fs.s3a.endpoint", os.environ["MINIO_ENDPOINT"])
        .config("spark.hadoop.fs.s3a.access.key", os.environ["LAKE_ACCESS_KEY"])
        .config("spark.hadoop.fs.s3a.secret.key", os.environ["LAKE_SECRET_KEY"])
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
        .config("spark.sql.shuffle.partitions", "3")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )


def path(zone, name):
    return f"{LAKE}/{zone}/{name}"


def read(spark, zone, name):
    return spark.read.format("delta").load(path(zone, name))


def write(df, zone, name, partition=None, mode="overwrite"):
    writer = df.write.format("delta").mode(mode)
    if mode == "overwrite":
        writer = writer.option("overwriteSchema", "true")
    if partition:
        writer = writer.partitionBy(partition)
    writer.save(path(zone, name))
    logger.info("%s/%s écrit", zone, name)


def ingest_database(spark):
    properties = {"user": "lakehouse_reader", "password": os.environ["LAKE_DB_PASSWORD"], "driver": "org.postgresql.Driver"}
    for name, table in DATABASE_TABLES.items():
        df = spark.read.jdbc(os.environ["POSTGRES_JDBC_URL"], table, properties=properties)
        write(df.withColumn("_ingested_at", F.current_timestamp()), "raw", name)


def ingest_catalog(spark):
    with pymongo.MongoClient(os.environ["MONGO_URL"]) as client:
        documents = list(client.get_default_database()["catalog"].find({}, {"_id": 0}))
    rows = [
        (
            document.get("product_id"),
            document.get("name"),
            document.get("category"),
            document.get("price_cents"),
            document.get("status"),
            json.dumps(document.get("attributes", {}), ensure_ascii=False),
        )
        for document in documents
    ]
    df = spark.createDataFrame(rows, CATALOG_SCHEMA)
    write(df.withColumn("_ingested_at", F.current_timestamp()), "raw", "catalog")


def ingest_events(spark):
    stream = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"])
        .option("subscribe", EVENT_TOPICS)
        .option("startingOffsets", "earliest")
        .option("failOnDataLoss", "false")
        .load()
        .select(
            "topic", "partition", "offset", F.col("timestamp").alias("kafka_timestamp"),
            F.col("key").cast("string").alias("key"), F.col("value").cast("string").alias("value"),
        )
    )
    DeltaTable.createIfNotExists(spark).location(path("raw", "events")).addColumns(stream.schema).execute()
    before = read(spark, "raw", "events").count()
    (
        stream.writeStream.format("delta")
        .option("checkpointLocation", f"{LAKE}/_checkpoints/raw_events_cluster")
        .outputMode("append")
        .trigger(availableNow=True)
        .start(path("raw", "events"))
        .awaitTermination()
    )
    after = read(spark, "raw", "events").count()
    logger.info("raw/events : %s nouveaux événements, %s au total", after - before, after)


def run_raw(spark):
    ingest_database(spark)
    ingest_catalog(spark)
    ingest_events(spark)


def store(spark, name, result, partition=None):
    valid, rejected = result
    valid = valid.cache()
    rejected = rejected.cache()
    write(valid, "staging", name, partition)
    write(rejected, "quarantine", name)
    counts = (valid.count(), rejected.count())
    report = [(datetime.now(timezone.utc), name, counts[0] + counts[1], counts[0], counts[1])]
    write(spark.createDataFrame(report, REPORT_SCHEMA), "quality", "report", mode="append")
    logger.info("qualité %s : %s valides, %s en quarantaine", name, counts[0], counts[1])


def run_staging(spark):
    salt = os.environ["PSEUDO_SALT"]
    store(spark, "products", rules.clean_products(read(spark, "raw", "catalog")))
    store(spark, "warehouses", rules.clean_warehouses(read(spark, "raw", "warehouses")))
    store(spark, "customers", rules.clean_customers(read(spark, "raw", "customers"), salt))
    products = read(spark, "staging", "products")
    warehouses = read(spark, "staging", "warehouses")
    store(spark, "stock", rules.clean_stock(read(spark, "raw", "stock"), products, warehouses))
    store(spark, "orders", rules.clean_orders(read(spark, "raw", "orders"), read(spark, "staging", "customers")))
    orders = read(spark, "staging", "orders")
    store(spark, "order_items", rules.clean_order_items(read(spark, "raw", "order_items"), orders, products))
    product_ids = [row.product_id for row in products.select("product_id").collect()]
    warehouse_ids = [row.warehouse_id for row in warehouses.select("warehouse_id").collect()]
    store(spark, "events", rules.clean_events(read(spark, "raw", "events"), product_ids, warehouse_ids), "event_date")


def run_curated(spark):
    lines = rules.order_lines(
        read(spark, "staging", "order_items"),
        read(spark, "staging", "orders"),
        read(spark, "staging", "products"),
        read(spark, "staging", "customers"),
    )
    write(lines, "curated", "order_lines", "order_date")
    write(rules.warehouse_fill(read(spark, "staging", "stock"), read(spark, "staging", "warehouses")), "curated", "warehouse_fill")
    write(rules.warehouse_movements(read(spark, "staging", "events")), "curated", "warehouse_movements")


def run_consumption(spark):
    lines = read(spark, "curated", "order_lines")
    write(rules.revenue_by_day(lines), "consumption", "revenue_by_day")
    write(rules.sales_by(lines, "category"), "consumption", "revenue_by_category")
    write(rules.sales_by(lines, "product_id", "product_name"), "consumption", "top_products")
    write(rules.low_stock(read(spark, "staging", "stock"), read(spark, "staging", "products")), "consumption", "low_stock")
    write(read(spark, "curated", "warehouse_fill"), "consumption", "warehouse_fill")


def run_catalog(spark):
    rows = []
    for zone, name, source, owner, personal_data, description in DATASETS:
        table = DeltaTable.forPath(spark, path(zone, name))
        last = table.history(1).select("version", "timestamp").first()
        rows.append((zone, name, description, source, owner, personal_data, table.toDF().count(), last.version, last.timestamp))
    columns = "zone string, dataset string, description string, source string, owner string, personal_data string, rows long, version long, updated_at timestamp"
    df = spark.createDataFrame(rows, columns)
    write(df, "catalog", "datasets")
    df.select("zone", "dataset", "source", "owner", "personal_data", "rows", "version", "updated_at").show(50, truncate=False)


def run_optimize(spark):
    for zone, name in (("raw", "events"), ("staging", "events")):
        before = len(read(spark, zone, name).inputFiles())
        DeltaTable.forPath(spark, path(zone, name)).optimize().executeCompaction()
        after = len(read(spark, zone, name).inputFiles())
        logger.info("compaction %s/%s : %s fichiers avant, %s après", zone, name, before, after)


def run_show(spark):
    for name in ("revenue_by_day", "revenue_by_category", "top_products", "low_stock", "warehouse_fill"):
        print(f"consumption/{name}")
        read(spark, "consumption", name).show(10, truncate=False)
    print("quality/report (dernier passage)")
    read(spark, "quality", "report").orderBy(F.desc("run_at")).show(7, truncate=False)
    print("quarantine/events")
    read(spark, "quarantine", "events").groupBy("errors").count().show(20, truncate=False)


def run_time_travel(spark):
    table_path = path("consumption", "warehouse_fill")
    table = DeltaTable.forPath(spark, table_path)
    good_version = table.history(1).first().version
    print(f"version {good_version} : {table.toDF().count()} lignes")
    table.toDF().limit(0).write.format("delta").mode("overwrite").save(table_path)
    print(f"après l'écrasement par erreur : {spark.read.format('delta').load(table_path).count()} lignes")
    old = spark.read.format("delta").option("versionAsOf", good_version).load(table_path)
    print(f"lecture de la version {good_version} : {old.count()} lignes")
    table.restoreToVersion(good_version)
    print(f"après restauration : {spark.read.format('delta').load(table_path).count()} lignes")
    table.history().select("version", "timestamp", "operation").show(6, truncate=False)


STAGES = {
    "raw": [run_raw],
    "staging": [run_staging],
    "curated": [run_curated],
    "consumption": [run_consumption],
    "catalog": [run_catalog],
    "all": [run_raw, run_staging, run_curated, run_consumption, run_catalog],
    "optimize": [run_optimize],
    "show": [run_show],
    "time-travel": [run_time_travel],
}


def main():
    parser = argparse.ArgumentParser(description="Pipeline batch du Data Lake Market")
    parser.add_argument("--stage", choices=STAGES, default="all")
    args = parser.parse_args()

    spark = build_session()
    spark.sparkContext.setLogLevel("ERROR")
    for step in STAGES[args.stage]:
        step(spark)
    spark.stop()


if __name__ == "__main__":
    main()
