import logging
import os
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from transforms import (
    fraud_alerts,
    orders_metrics,
    parse_events,
    prepare,
    stock_alerts,
    warehouse_alerts,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("streaming")

BOOTSTRAP = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
WATERMARK = os.environ.get("WATERMARK", "2 minutes")
FRAUD_THRESHOLD = int(os.environ.get("FRAUD_THRESHOLD", "5"))
STOCK_THRESHOLD = int(os.environ.get("STOCK_THRESHOLD", "3"))
FILL_THRESHOLD = float(os.environ.get("FILL_THRESHOLD", "0.9"))
INPUT_TOPICS = "orders.events,payments.events,stock.events,logistics.movements"


def start(name, df, key, topic):
    columns = [F.col(column) for column in df.columns]
    output = df.select(F.col(key).cast("string").alias("key"), F.to_json(F.struct(*columns)).alias("value"))
    return (
        output.writeStream.queryName(name)
        .format("kafka")
        .option("kafka.bootstrap.servers", BOOTSTRAP)
        .option("topic", topic)
        .option("checkpointLocation", f"/checkpoints/{name}")
        .outputMode("update")
        .trigger(processingTime="5 seconds")
        .start()
    )


def report(queries):
    for query in queries:
        progress = query.lastProgress
        if progress:
            lag = progress["sources"][0]["metrics"].get("avgOffsetsBehindLatest", "0.0")
            logger.info(
                "%s : lot %s, %s lignes, %.1f lignes/s, retard moyen %s messages, filigrane %s",
                query.name, progress["batchId"], progress["numInputRows"], progress.get("processedRowsPerSecond", 0.0),
                lag, progress["eventTime"].get("watermark", "-"),
            )


def main():
    spark = (
        SparkSession.builder.appName("market-streaming")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "3")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", BOOTSTRAP)
        .option("subscribe", INPUT_TOPICS)
        .option("startingOffsets", "earliest")
        .option("failOnDataLoss", "false")
        .load()
    )
    events = parse_events(raw)

    queries = [
        start("metrics_orders", orders_metrics(prepare(events, WATERMARK)), "window_start", "metrics.orders"),
        start("alerts_fraud", fraud_alerts(prepare(events, WATERMARK), FRAUD_THRESHOLD), "alert_id", "alerts"),
        start("alerts_stock", stock_alerts(prepare(events, WATERMARK), STOCK_THRESHOLD), "alert_id", "alerts"),
        start("alerts_warehouse", warehouse_alerts(prepare(events, WATERMARK), FILL_THRESHOLD), "alert_id", "alerts"),
    ]
    logger.info("%s requêtes démarrées, filigrane %s", len(queries), WATERMARK)

    while not spark.streams.awaitAnyTermination(10):
        report(queries)
    for query in queries:
        if query.exception():
            logger.error("requête %s arrêtée : %s", query.name, query.exception())
    sys.exit(1)


if __name__ == "__main__":
    main()
