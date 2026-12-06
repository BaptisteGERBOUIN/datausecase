import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from app.core import events
from test_orders import make_client, post

CONTRACTS = Path(__file__).resolve().parents[3] / "contracts" / "events"


class FakeProducer:
    def __init__(self, broken=False):
        self.messages = []
        self.broken = broken

    def produce(self, topic, key, value, on_delivery):
        if self.broken:
            raise BufferError("broker injoignable")
        self.messages.append((topic, key, json.loads(value)))

    def poll(self, timeout):
        pass


@pytest.fixture
def kafka(monkeypatch):
    producer = FakeProducer()
    monkeypatch.setattr(events, "get_producer", lambda: producer)
    return producer


def check_contract(messages):
    for topic, key, event in messages:
        schema = json.loads((CONTRACTS / f"{topic}.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(event)
        assert key == str(event["payload"]["order_id"])
        assert event["payload"]["source"] == "orders-service"


def sequence(kafka):
    return [(topic, event["type"]) for topic, key, event in kafka.messages]


def test_commande_payee_publie_ses_evenements(monkeypatch, kafka):
    client, world = make_client(monkeypatch)
    post(client)
    assert sequence(kafka) == [
        ("orders.events", "order.created"),
        ("stock.events", "stock.reserved"),
        ("payments.events", "payment.accepted"),
        ("orders.events", "order.paid"),
    ]
    check_contract(kafka.messages)


def test_paiement_refuse_publie_la_compensation(monkeypatch, kafka):
    client, world = make_client(monkeypatch)
    world.payment = "refused"
    post(client)
    assert sequence(kafka) == [
        ("orders.events", "order.created"),
        ("stock.events", "stock.reserved"),
        ("payments.events", "payment.refused"),
        ("stock.events", "stock.released"),
        ("orders.events", "order.cancelled"),
    ]
    check_contract(kafka.messages)
    assert kafka.messages[-1][2]["payload"]["status"] == "paiement_echec"


def test_stock_refuse_publie_une_annulation(monkeypatch, kafka):
    client, world = make_client(monkeypatch)
    world.stock_refusal = "INSUFFICIENT_STOCK"
    post(client)
    assert sequence(kafka) == [("orders.events", "order.created"), ("orders.events", "order.cancelled")]
    check_contract(kafka.messages)


def test_rejeu_ne_republie_rien(monkeypatch, kafka):
    client, world = make_client(monkeypatch)
    post(client)
    count = len(kafka.messages)
    post(client)
    assert len(kafka.messages) == count


def test_kafka_en_panne_ne_bloque_pas_la_commande(monkeypatch):
    monkeypatch.setattr(events, "get_producer", lambda: FakeProducer(broken=True))
    client, world = make_client(monkeypatch)
    response = post(client)
    assert response.status_code == 201
    assert response.json()["status"] == "payee"
