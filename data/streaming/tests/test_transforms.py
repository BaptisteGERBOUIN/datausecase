import json

import pytest
from pyspark.sql import SparkSession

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


def event(event_type, payload, event_id, occurred_at="2026-12-06T10:00:10.000Z"):
    return json.dumps({"event_id": event_id, "type": event_type, "occurred_at": occurred_at, "payload": payload})


def events_from(spark, messages):
    raw = spark.createDataFrame([("t", message) for message in messages], ["topic", "value"])
    return parse_events(raw)


def test_evenement_mal_forme_est_ignore(spark):
    events = events_from(spark, ["pas du json", event("order.paid", {"order_id": 1, "total_cents": 500}, "a"), '{"type": "x"}'])
    assert events.count() == 1


def test_les_doublons_sont_supprimes(spark):
    message = event("order.paid", {"order_id": 1, "total_cents": 500}, "same-id")
    events = prepare(events_from(spark, [message, message, message]), "2 minutes")
    assert events.count() == 1


def test_commandes_par_fenetre(spark):
    messages = [
        event("order.created", {"order_id": 1, "total_cents": 1000}, "1"),
        event("order.created", {"order_id": 2, "total_cents": 2000}, "2"),
        event("order.paid", {"order_id": 1, "total_cents": 1000}, "3"),
        event("order.cancelled", {"order_id": 2, "total_cents": 2000}, "4"),
    ]
    rows = orders_metrics(events_from(spark, messages), "1 minute", "1 minute").collect()
    assert len(rows) == 1
    assert (rows[0].created, rows[0].paid, rows[0].cancelled, rows[0].revenue_cents) == (2, 1, 1, 1000)


def test_chiffre_d_affaires_nul_sans_paiement(spark):
    rows = orders_metrics(events_from(spark, [event("order.created", {"order_id": 1, "total_cents": 900}, "1")]), "1 minute", "1 minute").collect()
    assert rows[0].revenue_cents == 0


def refusals(customer_id, count, minute="10:00"):
    return [
        event("payment.refused", {"order_id": index, "customer_id": customer_id, "amount_cents": 100}, f"{customer_id}-{minute}-{index}", f"2026-12-06T{minute}:10.000Z")
        for index in range(count)
    ]


def test_cinq_refus_du_meme_client_declenchent_une_alerte(spark):
    alerts = fraud_alerts(events_from(spark, refusals(3, 5)), 5).collect()
    assert len(alerts) == 1
    assert alerts[0].type == "fraud_suspicion"
    assert alerts[0].entity == "customer:3"
    assert alerts[0].value == 5.0
    assert alerts[0].alert_id == "fraud_suspicion|customer:3|2026-12-06T10:00:00"


def test_quatre_refus_ou_clients_differents_ne_declenchent_rien(spark):
    messages = refusals(3, 4) + refusals(4, 4)
    assert fraud_alerts(events_from(spark, messages), 5).count() == 0


def test_refus_repartis_sur_deux_minutes_ne_declenchent_rien(spark):
    messages = refusals(3, 3, "10:00") + refusals(3, 3, "10:01")
    assert fraud_alerts(events_from(spark, messages), 5).count() == 0


def test_stock_bas(spark):
    messages = [
        event("stock.updated", {"product_id": 7, "warehouse_id": 2, "quantity": 9}, "1"),
        event("stock.updated", {"product_id": 7, "warehouse_id": 2, "quantity": 2}, "2"),
        event("stock.updated", {"product_id": 8, "warehouse_id": 2, "quantity": 12}, "3"),
    ]
    alerts = stock_alerts(events_from(spark, messages), 3).collect()
    assert [(alert.entity, alert.value) for alert in alerts] == [("product:7", 2.0)]


def test_entrepot_au_dessus_de_90_pour_cent(spark):
    def movement(warehouse_id, occupied, event_id):
        payload = {"warehouse_id": warehouse_id, "product_id": 1, "movement": "in", "quantity": 1,
                   "occupied_units": occupied, "capacity_units": 100}
        return event("warehouse.movement", payload, event_id)

    messages = [movement(1, 85, "1"), movement(1, 93, "2"), movement(2, 90, "3")]
    alerts = warehouse_alerts(events_from(spark, messages), 0.9).collect()
    assert [(alert.entity, alert.value) for alert in alerts] == [("warehouse:1", 93.0)]
    assert alerts[0].message == "Entrepôt 1 rempli à 93.0 %"


def test_chaque_paiement_refuse_donne_une_alerte(spark):
    alerts = payment_alerts(events_from(spark, refusals(3, 2))).collect()
    assert sorted(alert.entity for alert in alerts) == ["order:0", "order:1"]
    assert alerts[0].type == "payment_failed"


def test_pic_de_commandes(spark):
    messages = [event("order.created", {"order_id": index, "total_cents": 100}, str(index)) for index in range(3)]
    assert spike_alerts(events_from(spark, messages), 4).count() == 0
    alerts = spike_alerts(events_from(spark, messages), 3).collect()
    assert [(alert.entity, alert.value) for alert in alerts] == [("shop:1", 3.0)]


def test_seul_le_panier_sans_commande_est_abandonne(spark):
    messages = [
        event("add_to_cart", {"session_id": "s-000001", "product_id": 1, "quantity": 2}, "1"),
        event("add_to_cart", {"session_id": "s-000002", "product_id": 1, "quantity": 1}, "2"),
        event("order.created", {"order_id": 9, "session_id": "s-000002", "total_cents": 100}, "3"),
    ]
    alerts = cart_alerts(events_from(spark, messages), "2 minutes").collect()
    assert [(alert.entity, alert.value) for alert in alerts] == [("session:s-000001", 2.0)]
