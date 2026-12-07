import logging
import os
import sys

from prometheus_client import start_http_server
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

import metrics
from transforms import (
    cart_alerts,
    fraud_alerts,
    orders_metrics,
    parse_events,
    payment_alerts,
    prepare,
    spike_alerts,
    stock_alerts,
    warehouse_alerts,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("streaming")

BOOTSTRAP = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
WATERMARK = os.environ.get("WATERMARK", "2 minutes")
TRIGGER = os.environ.get("TRIGGER", "5 seconds")
FRAUD_THRESHOLD = int(os.environ.get("FRAUD_THRESHOLD", "5"))
STOCK_THRESHOLD = int(os.environ.get("STOCK_THRESHOLD", "3"))
FILL_THRESHOLD = float(os.environ.get("FILL_THRESHOLD", "0.9"))
SPIKE_THRESHOLD = int(os.environ.get("SPIKE_THRESHOLD", "300"))
CART_GAP = os.environ.get("CART_GAP", "30 minutes")
METRICS_PORT = int(os.environ.get("METRICS_PORT", "8000"))
INPUT_TOPICS = "orders.events,payments.events,stock.events,logistics.movements"
CART_TOPICS = "orders.events,clickstream"


def start(name, df, key, topic, mode="update"):
    columns = [F.col(column) for column in df.columns]
    output = df.select(F.col(key).cast("string").alias("key"), F.to_json(F.struct(*columns)).alias("value"))
    return (
        output.writeStream.queryName(name)
        .format("kafka")
        .option("kafka.bootstrap.servers", BOOTSTRAP)
        .option("topic", topic)
        .option("checkpointLocation", f"/checkpoints/{name}")
        .outputMode(mode)
        .trigger(processingTime=TRIGGER)
        .start()
    )


def collect(queries, seen):
    for query in queries:
        for progress in query.recentProgress:
            if progress["timestamp"] > seen.get(query.name, ""):
                metrics.record(query.name, progress)
                seen[query.name] = progress["timestamp"]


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

    def read_events(topics):
        return parse_events(
            spark.readStream.format("kafka")
            .option("kafka.bootstrap.servers", BOOTSTRAP)
            .option("subscribe", topics)
            .option("startingOffsets", "earliest")
            .option("failOnDataLoss", "false")
            .load()
        )

    events = read_events(INPUT_TOPICS)
    carts = read_events(CART_TOPICS)

    queries = [
        start("metrics_orders", orders_metrics(prepare(events, WATERMARK)), "window_start", "metrics.orders"),
        start("alerts_fraud", fraud_alerts(prepare(events, WATERMARK), FRAUD_THRESHOLD), "alert_id", "alerts"),
        start("alerts_stock", stock_alerts(prepare(events, WATERMARK), STOCK_THRESHOLD), "alert_id", "alerts"),
        start("alerts_warehouse", warehouse_alerts(prepare(events, WATERMARK), FILL_THRESHOLD), "alert_id", "alerts"),
        start("alerts_payment", payment_alerts(prepare(events, WATERMARK)), "alert_id", "alerts"),
        start("alerts_spike", spike_alerts(prepare(events, WATERMARK), SPIKE_THRESHOLD), "alert_id", "alerts"),
        start("alerts_cart", cart_alerts(prepare(carts, WATERMARK), CART_GAP), "alert_id", "alerts", "append"),
    ]
    logger.info("%s requêtes démarrées, filigrane %s", len(queries), WATERMARK)

    start_http_server(METRICS_PORT)
    seen = {}
    rounds = 0
    while not spark.streams.awaitAnyTermination(5):
        collect(queries, seen)
        rounds += 1
        if rounds % 2 == 0:
            report(queries)
    for query in queries:
        if query.exception():
            logger.error("requête %s arrêtée : %s", query.name, query.exception())
    sys.exit(1)


if __name__ == "__main__":
    main()
