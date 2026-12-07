from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F
from pyspark.sql.types import ArrayType, LongType, StringType, StructField, StructType

ORDER_STATUSES = [
    "en_attente", "payee", "en_preparation", "livree", "paiement_echec", "annulee", "compensation_en_attente",
]
PAID_STATUSES = ["payee", "en_preparation", "livree"]
EVENT_TYPES = [
    "order.created", "order.paid", "order.cancelled", "payment.accepted", "payment.refused",
    "stock.reserved", "stock.released", "stock.updated", "warehouse.movement", "delivery.completed",
    "page_view", "add_to_cart",
]
LOW_STOCK = 3
FILL_ALERT = 90.0

ITEM = StructType([StructField(name, LongType()) for name in ("product_id", "quantity", "unit_price_cents")])
PAYLOAD = StructType(
    [
        StructField(name, LongType())
        for name in (
            "order_id", "customer_id", "total_cents", "amount_cents", "product_id", "warehouse_id",
            "quantity", "occupied_units", "capacity_units",
        )
    ]
    + [StructField(name, StringType()) for name in ("status", "reason", "source", "movement", "session_id")]
    + [StructField("items", ArrayType(ITEM))]
)
EVENT = StructType(
    [
        StructField("event_id", StringType()),
        StructField("type", StringType()),
        StructField("occurred_at", StringType()),
        StructField("payload", PAYLOAD),
    ]
)


def apply_rules(df: DataFrame, keys, rules):
    ranked = df.withColumn("_rank", F.row_number().over(Window.partitionBy(*keys).orderBy(F.lit(1))))
    checks = [F.when(condition, F.lit(name)) for name, condition in rules]
    checks.append(F.when(F.col("_rank") > 1, F.lit("doublon")))
    flagged = ranked.withColumn("errors", F.array_compact(F.array(*checks))).drop("_rank")
    valid = flagged.where(F.size("errors") == 0).drop("errors")
    rejected = flagged.where(F.size("errors") > 0)
    return valid, rejected


def flag_known(df: DataFrame, column: str, reference: DataFrame, reference_column: str, flag: str) -> DataFrame:
    known = reference.select(F.col(reference_column).alias(column)).distinct().withColumn(flag, F.lit(True))
    return df.join(known, on=column, how="left").fillna(False, subset=[flag])


def clean_products(raw: DataFrame):
    return apply_rules(
        raw.select("product_id", "name", "category", "price_cents", "status"),
        ["product_id"],
        [
            ("identifiant manquant", F.col("product_id").isNull()),
            ("nom vide", F.col("name").isNull() | (F.trim("name") == "")),
            ("prix invalide", F.col("price_cents").isNull() | (F.col("price_cents") <= 0)),
            ("statut inconnu", F.col("status").isNull() | ~F.col("status").isin("active", "inactive")),
        ],
    )


def clean_warehouses(raw: DataFrame):
    return apply_rules(
        raw.select(F.col("id").alias("warehouse_id"), "name", "capacity_units"),
        ["warehouse_id"],
        [
            ("identifiant manquant", F.col("warehouse_id").isNull()),
            ("capacité invalide", F.col("capacity_units").isNull() | (F.col("capacity_units") <= 0)),
        ],
    )


def clean_customers(raw: DataFrame, salt: str):
    email = F.lower(F.trim(F.col("email")))
    pseudonymized = raw.select(
        F.col("id").alias("customer_id"),
        F.when(email.rlike("^[^@ ]+@[^@ ]+$"), F.sha2(F.concat(F.lit(salt), email), 256)).alias("customer_key"),
    )
    return apply_rules(
        pseudonymized,
        ["customer_id"],
        [
            ("identifiant manquant", F.col("customer_id").isNull()),
            ("email absent ou invalide", F.col("customer_key").isNull()),
        ],
    )


def clean_stock(raw: DataFrame, products: DataFrame, warehouses: DataFrame):
    df = flag_known(raw.select("product_id", "warehouse_id", "quantity"), "product_id", products, "product_id", "_product")
    df = flag_known(df, "warehouse_id", warehouses, "warehouse_id", "_warehouse")
    valid, rejected = apply_rules(
        df,
        ["product_id"],
        [
            ("produit inconnu", ~F.col("_product")),
            ("entrepôt inconnu", ~F.col("_warehouse")),
            ("quantité négative ou vide", F.col("quantity").isNull() | (F.col("quantity") < 0)),
        ],
    )
    return valid.drop("_product", "_warehouse"), rejected.drop("_product", "_warehouse")


def clean_orders(raw: DataFrame, customers: DataFrame):
    columns = raw.select(
        F.col("id").alias("order_id"), "customer_id", "status", "total_cents", "created_at", "failure_reason"
    )
    df = flag_known(columns, "customer_id", customers, "customer_id", "_customer")
    valid, rejected = apply_rules(
        df,
        ["order_id"],
        [
            ("client inconnu", ~F.col("_customer")),
            ("statut inconnu", F.col("status").isNull() | ~F.col("status").isin(ORDER_STATUSES)),
            ("montant négatif ou vide", F.col("total_cents").isNull() | (F.col("total_cents") < 0)),
            ("date vide", F.col("created_at").isNull()),
        ],
    )
    return valid.drop("_customer"), rejected.drop("_customer")


def clean_order_items(raw: DataFrame, orders: DataFrame, products: DataFrame):
    columns = raw.select(F.col("id").alias("item_id"), "order_id", "product_id", "quantity", "unit_price_cents")
    df = flag_known(columns, "order_id", orders, "order_id", "_order")
    df = flag_known(df, "product_id", products, "product_id", "_product")
    valid, rejected = apply_rules(
        df,
        ["item_id"],
        [
            ("commande inconnue", ~F.col("_order")),
            ("produit inconnu", ~F.col("_product")),
            ("quantité invalide", F.col("quantity").isNull() | (F.col("quantity") <= 0)),
            ("prix négatif ou vide", F.col("unit_price_cents").isNull() | (F.col("unit_price_cents") < 0)),
        ],
    )
    return valid.drop("_order", "_product"), rejected.drop("_order", "_product")


def parse_events(raw: DataFrame) -> DataFrame:
    parsed = raw.select("topic", "value", F.from_json("value", EVENT).alias("e"))
    return parsed.select(
        "topic",
        "value",
        F.col("e.event_id").alias("event_id"),
        F.col("e.type").alias("type"),
        F.to_timestamp("e.occurred_at", "yyyy-MM-dd'T'HH:mm:ss.SSSX").alias("event_time"),
        "e.payload.*",
    )


def clean_events(raw: DataFrame, product_ids, warehouse_ids):
    events = parse_events(raw).withColumn("event_date", F.to_date("event_time"))
    unknown_item = F.exists("items", lambda item: ~item["product_id"].isin(product_ids))
    invalid_item = F.exists("items", lambda item: item["quantity"] <= 0)
    return apply_rules(
        events,
        [F.coalesce("event_id", "value")],
        [
            ("message illisible", F.col("event_id").isNull()),
            ("type inconnu", F.col("type").isNull() | ~F.col("type").isin(EVENT_TYPES)),
            ("date invalide", F.col("event_time").isNull()),
            ("quantité négative", (F.col("quantity") < 0) | invalid_item),
            ("montant négatif", (F.col("total_cents") < 0) | (F.col("amount_cents") < 0)),
            ("produit inconnu", ~F.col("product_id").isin(product_ids) | unknown_item),
            ("entrepôt inconnu", ~F.col("warehouse_id").isin(warehouse_ids)),
        ],
    )


def order_lines(items: DataFrame, orders: DataFrame, products: DataFrame, customers: DataFrame) -> DataFrame:
    return (
        items.join(orders, "order_id")
        .join(products.select("product_id", F.col("name").alias("product_name"), "category"), "product_id")
        .join(customers, "customer_id")
        .select(
            "order_id",
            F.to_date("created_at").alias("order_date"),
            "status",
            "customer_key",
            "product_id",
            "product_name",
            "category",
            "quantity",
            "unit_price_cents",
            (F.col("quantity") * F.col("unit_price_cents")).alias("line_total_cents"),
        )
    )


def warehouse_fill(stock: DataFrame, warehouses: DataFrame) -> DataFrame:
    occupied = stock.groupBy("warehouse_id").agg(F.sum("quantity").alias("occupied_units"))
    return (
        warehouses.join(occupied, "warehouse_id", "left")
        .fillna(0, subset=["occupied_units"])
        .withColumn("fill_rate", F.round(F.col("occupied_units") / F.col("capacity_units") * 100, 1))
        .withColumn("is_alert", F.col("fill_rate") > FILL_ALERT)
    )


def warehouse_movements(events: DataFrame) -> DataFrame:
    return (
        events.where(F.col("type") == "warehouse.movement")
        .groupBy("event_date", "warehouse_id")
        .agg(
            F.sum(F.when(F.col("movement") == "in", F.col("quantity")).otherwise(0)).alias("units_in"),
            F.sum(F.when(F.col("movement") == "out", F.col("quantity")).otherwise(0)).alias("units_out"),
        )
    )


def revenue_by_day(lines: DataFrame) -> DataFrame:
    return (
        lines.where(F.col("status").isin(PAID_STATUSES))
        .groupBy("order_date")
        .agg(F.countDistinct("order_id").alias("orders"), F.sum("line_total_cents").alias("revenue_cents"))
        .withColumn("average_basket_cents", F.round(F.col("revenue_cents") / F.col("orders")).cast("long"))
    )


def sales_by(lines: DataFrame, *columns) -> DataFrame:
    return (
        lines.where(F.col("status").isin(PAID_STATUSES))
        .groupBy(*columns)
        .agg(F.sum("quantity").alias("units"), F.sum("line_total_cents").alias("revenue_cents"))
        .orderBy(F.desc("revenue_cents"))
    )


def low_stock(stock: DataFrame, products: DataFrame) -> DataFrame:
    return (
        stock.where(F.col("quantity") <= LOW_STOCK)
        .join(products.select("product_id", "name", "category"), "product_id")
        .select("product_id", "name", "category", "warehouse_id", "quantity")
    )
