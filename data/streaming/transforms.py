from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import LongType, StringType, StructField, StructType

PAYLOAD = StructType(
    [
        StructField(name, LongType())
        for name in (
            "order_id", "customer_id", "total_cents", "amount_cents", "product_id", "warehouse_id",
            "quantity", "occupied_units", "capacity_units",
        )
    ]
    + [StructField(name, StringType()) for name in ("status", "reason", "source", "movement", "session_id")]
)

EVENT = StructType(
    [
        StructField("event_id", StringType()),
        StructField("type", StringType()),
        StructField("occurred_at", StringType()),
        StructField("payload", PAYLOAD),
    ]
)

TIME_FORMAT = "yyyy-MM-dd'T'HH:mm:ss.SSSX"


def parse_events(raw: DataFrame) -> DataFrame:
    return (
        raw.select(F.from_json(F.col("value").cast("string"), EVENT).alias("e"), F.col("topic"))
        .select(
            "topic",
            F.col("e.event_id").alias("event_id"),
            F.col("e.type").alias("type"),
            F.to_timestamp(F.col("e.occurred_at"), TIME_FORMAT).alias("event_time"),
            "e.payload.*",
        )
        .where(F.col("event_id").isNotNull() & F.col("event_time").isNotNull())
    )


def prepare(events: DataFrame, watermark: str) -> DataFrame:
    return events.withWatermark("event_time", watermark).dropDuplicates(["event_id", "event_time"])


def orders_metrics(events: DataFrame, window: str = "1 minute", slide: str = "10 seconds") -> DataFrame:
    orders = events.where(F.col("type").isin("order.created", "order.paid", "order.cancelled"))
    return (
        orders.groupBy(F.window("event_time", window, slide))
        .agg(
            F.count(F.when(F.col("type") == "order.created", 1)).alias("created"),
            F.count(F.when(F.col("type") == "order.paid", 1)).alias("paid"),
            F.count(F.when(F.col("type") == "order.cancelled", 1)).alias("cancelled"),
            F.coalesce(F.sum(F.when(F.col("type") == "order.paid", F.col("total_cents"))), F.lit(0)).alias("revenue_cents"),
        )
        .select(
            F.col("window.start").alias("window_start"),
            F.col("window.end").alias("window_end"),
            "created", "paid", "cancelled", "revenue_cents",
        )
    )


def to_alert(df: DataFrame, alert_type: str, severity: str, entity: F.Column, message: F.Column) -> DataFrame:
    start = F.date_format(F.col("window.start"), "yyyy-MM-dd'T'HH:mm:ss")
    return df.select(
        F.concat_ws("|", F.lit(alert_type), entity, start).alias("alert_id"),
        F.lit(alert_type).alias("type"),
        F.lit(severity).alias("severity"),
        entity.alias("entity"),
        message.alias("message"),
        F.col("value").cast("double").alias("value"),
        F.col("window.start").alias("window_start"),
        F.col("window.end").alias("window_end"),
    )


def fraud_alerts(events: DataFrame, threshold: int = 5) -> DataFrame:
    counts = (
        events.where(F.col("type") == "payment.refused")
        .groupBy(F.window("event_time", "1 minute"), F.col("customer_id"))
        .agg(F.count("*").alias("value"))
        .where(F.col("value") >= threshold)
    )
    return to_alert(
        counts, "fraud_suspicion", "high",
        F.concat(F.lit("customer:"), F.col("customer_id").cast("string")),
        F.format_string("%d paiements refusés en 1 minute pour le client %d", F.col("value"), F.col("customer_id")),
    )


def stock_alerts(events: DataFrame, threshold: int = 3) -> DataFrame:
    lows = (
        events.where(F.col("type") == "stock.updated")
        .groupBy(F.window("event_time", "1 minute"), F.col("product_id"))
        .agg(F.min("quantity").alias("value"))
        .where(F.col("value") <= threshold)
    )
    return to_alert(
        lows, "stock_low", "high",
        F.concat(F.lit("product:"), F.col("product_id").cast("string")),
        F.format_string("Stock du produit %d à %d unités", F.col("product_id"), F.col("value")),
    )


def warehouse_alerts(events: DataFrame, threshold: float = 0.9) -> DataFrame:
    fills = (
        events.where(F.col("type") == "warehouse.movement")
        .groupBy(F.window("event_time", "1 minute"), F.col("warehouse_id"))
        .agg(F.max(F.col("occupied_units") / F.col("capacity_units") * 100).alias("value"))
        .where(F.col("value") > threshold * 100)
    )
    return to_alert(
        fills, "warehouse_full", "medium",
        F.concat(F.lit("warehouse:"), F.col("warehouse_id").cast("string")),
        F.format_string("Entrepôt %d rempli à %.1f %%", F.col("warehouse_id"), F.col("value")),
    )


def payment_alerts(events: DataFrame) -> DataFrame:
    refused = events.where(F.col("type") == "payment.refused").select(
        F.struct(F.col("event_time").alias("start"), F.col("event_time").alias("end")).alias("window"),
        "order_id",
        "customer_id",
        F.col("amount_cents").alias("value"),
    )
    return to_alert(
        refused, "payment_failed", "medium",
        F.concat(F.lit("order:"), F.col("order_id").cast("string")),
        F.format_string("Paiement refusé pour la commande %d (client %d)", F.col("order_id"), F.col("customer_id")),
    )


def spike_alerts(events: DataFrame, threshold: int = 300) -> DataFrame:
    counts = (
        events.where(F.col("type") == "order.created")
        .groupBy(F.window("event_time", "1 minute"))
        .agg(F.count("*").alias("value"))
        .where(F.col("value") >= threshold)
    )
    return to_alert(
        counts, "order_spike", "medium",
        F.lit("shop:1"),
        F.format_string("Pic de commandes : %d en 1 minute", F.col("value")),
    )


def cart_alerts(events: DataFrame, gap: str = "30 minutes") -> DataFrame:
    sessions = (
        events.where(F.col("type").isin("add_to_cart", "order.created") & F.col("session_id").isNotNull())
        .groupBy(F.session_window("event_time", gap).alias("window"), F.col("session_id"))
        .agg(
            F.coalesce(F.sum(F.when(F.col("type") == "add_to_cart", F.col("quantity"))), F.lit(0)).alias("value"),
            F.count(F.when(F.col("type") == "order.created", 1)).alias("orders"),
        )
        .where((F.col("value") > 0) & (F.col("orders") == 0))
    )
    return to_alert(
        sessions, "abandoned_cart", "low",
        F.concat(F.lit("session:"), F.col("session_id")),
        F.format_string("Panier abandonné (%d article(s), session %s)", F.col("value"), F.col("session_id")),
    )
