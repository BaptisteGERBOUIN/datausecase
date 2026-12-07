import json
from datetime import datetime

import pytest
from pyspark.sql import SparkSession

import rules


@pytest.fixture(scope="module")
def spark():
    session = (
        SparkSession.builder.master("local[1]")
        .appName("tests")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    yield session
    session.stop()


def errors_of(rejected, column):
    return {row[column]: row.errors for row in rejected.collect()}


def test_email_remplace_par_une_empreinte_stable(spark):
    raw = spark.createDataFrame(
        [(1, "Alice", "Alice@Example.com "), (2, "Bob", "alice@example.com"), (3, "Carl", "pas-un-email")],
        "id int, name string, email string",
    )
    valid, rejected = rules.clean_customers(raw, "sel")
    rows = {row.customer_id: row.customer_key for row in valid.collect()}
    assert set(valid.columns) == {"customer_id", "customer_key"}
    assert rows[1] == rows[2]
    assert len(rows[1]) == 64 and "alice" not in rows[1]
    assert errors_of(rejected, "customer_id") == {3: ["email absent ou invalide"]}
    assert "email" not in rejected.columns


def test_le_sel_change_l_empreinte(spark):
    raw = spark.createDataFrame([(1, "A", "a@b.fr")], "id int, name string, email string")
    first = rules.clean_customers(raw, "sel-1")[0].first().customer_key
    second = rules.clean_customers(raw, "sel-2")[0].first().customer_key
    assert first != second


def test_stock_invalide_en_quarantaine(spark):
    products = spark.createDataFrame([(1,), (2,), (3,)], "product_id int")
    warehouses = spark.createDataFrame([(1,)], "warehouse_id int")
    raw = spark.createDataFrame(
        [(1, 1, 5), (2, 1, -4), (3, 9, 2), (99, 1, 2), (1, 1, 5)], "product_id int, warehouse_id int, quantity int"
    )
    valid, rejected = rules.clean_stock(raw, products, warehouses)
    assert [(row.product_id, row.quantity) for row in valid.collect()] == [(1, 5)]
    errors = errors_of(rejected, "product_id")
    assert errors[2] == ["quantité négative ou vide"]
    assert errors[3] == ["entrepôt inconnu"]
    assert errors[99] == ["produit inconnu"]
    assert errors[1] == ["doublon"]


def message(event_id, event_type, payload):
    return json.dumps({"event_id": event_id, "type": event_type, "occurred_at": "2026-12-07T10:00:00.000Z", "payload": payload})


def test_evenements_mal_formes_en_quarantaine(spark):
    values = [
        message("ok", "stock.updated", {"product_id": 1, "warehouse_id": 1, "quantity": 0}),
        message("ok", "stock.updated", {"product_id": 1, "warehouse_id": 1, "quantity": 0}),
        message("negatif", "warehouse.movement", {"product_id": 1, "warehouse_id": 1, "quantity": -5}),
        message("inconnu", "stock.updated", {"product_id": 999, "warehouse_id": 1, "quantity": 5}),
        message("ligne", "order.created", {"order_id": 1, "items": [{"product_id": 999, "quantity": 1, "unit_price_cents": 5}]}),
        message("page", "page_view", {"session_id": "s-1", "product_id": None}),
        "ceci n'est pas du json",
    ]
    raw = spark.createDataFrame([("t", value) for value in values], "topic string, value string")
    valid, rejected = rules.clean_events(raw, [1, 2], [1, 2])
    assert sorted(row.event_id for row in valid.collect()) == ["ok", "page"]
    errors = {row.event_id: row.errors for row in rejected.collect()}
    assert errors["negatif"] == ["quantité négative"]
    assert errors["inconnu"] == ["produit inconnu"]
    assert errors["ligne"] == ["produit inconnu"]
    assert errors["ok"] == ["doublon"]
    assert "message illisible" in errors[None]


def lines(spark):
    orders = spark.createDataFrame(
        [(1, 10, "payee", 3000, datetime(2026, 12, 7, 9)), (2, 10, "paiement_echec", 1000, datetime(2026, 12, 7, 10))],
        "order_id int, customer_id int, status string, total_cents int, created_at timestamp",
    )
    items = spark.createDataFrame(
        [(1, 1, 1, 2, 1000), (2, 1, 2, 1, 1000), (3, 2, 1, 1, 1000)],
        "item_id int, order_id int, product_id int, quantity int, unit_price_cents int",
    )
    products = spark.createDataFrame([(1, "Casque", "audio"), (2, "Câble", "accessoire")], "product_id int, name string, category string")
    customers = spark.createDataFrame([(10, "abc")], "customer_id int, customer_key string")
    return rules.order_lines(items, orders, products, customers)


def test_chiffre_d_affaires_des_commandes_payees_seulement(spark):
    row = rules.revenue_by_day(lines(spark)).first()
    assert (row.orders, row.revenue_cents, row.average_basket_cents) == (1, 3000, 3000)


def test_ventes_par_categorie(spark):
    rows = rules.sales_by(lines(spark), "category").collect()
    assert [(row.category, row.revenue_cents) for row in rows] == [("audio", 2000), ("accessoire", 1000)]


def test_taux_de_remplissage_et_alerte(spark):
    stock = spark.createDataFrame([(1, 1, 95), (2, 2, 10)], "product_id int, warehouse_id int, quantity int")
    warehouses = spark.createDataFrame([(1, "Paris", 100), (2, "Lyon", 200), (3, "Vide", 50)], "warehouse_id int, name string, capacity_units int")
    rows = {row.warehouse_id: (row.fill_rate, row.is_alert) for row in rules.warehouse_fill(stock, warehouses).collect()}
    assert rows == {1: (95.0, True), 2: (5.0, False), 3: (0.0, False)}
