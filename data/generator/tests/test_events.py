import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from events import CAPACITY, FIRST_ORDER_ID, Shop

CONTRACTS = Path(__file__).resolve().parents[3] / "contracts" / "events"


def run(shop, orders):
    return [message for _ in range(orders) for message in shop.new_order()]


def test_tous_les_evenements_respectent_le_contrat():
    messages = run(Shop(refusal_rate=0.3, receipt_rate=0.5, seed=1), 300)
    for topic, key, event in messages:
        schema = json.loads((CONTRACTS / f"{topic}.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(event)


def test_meme_graine_meme_trafic():
    first = [(topic, key, event["type"], event["payload"]) for topic, key, event in run(Shop(0.1, 0.3, seed=7), 20)]
    second = [(topic, key, event["type"], event["payload"]) for topic, key, event in run(Shop(0.1, 0.3, seed=7), 20)]
    assert first == second


def test_les_identifiants_ne_rencontrent_pas_les_vraies_commandes():
    messages = run(Shop(0.1, 0.3, seed=2), 10)
    orders = {event["payload"]["order_id"] for topic, key, event in messages if topic == "orders.events"}
    assert min(orders) >= FIRST_ORDER_ID


def test_un_entrepot_ne_depasse_jamais_sa_capacite():
    shop = Shop(refusal_rate=0.0, receipt_rate=1.0, seed=3)
    for topic, key, event in run(shop, 500):
        if event["type"] == "warehouse.movement":
            payload = event["payload"]
            assert 0 <= payload["occupied_units"] <= CAPACITY[payload["warehouse_id"]]


def test_une_commande_refusee_libere_le_stock():
    messages = run(Shop(refusal_rate=1.0, receipt_rate=0.0, seed=4), 5)
    types = [event["type"] for topic, key, event in messages]
    assert types.count("payment.refused") == 5
    assert types.count("stock.released") == 5
    assert "order.paid" not in types


def test_les_evenements_d_un_entrepot_ont_la_meme_cle():
    messages = run(Shop(0.1, 0.5, seed=5), 100)
    for topic, key, event in messages:
        if topic == "logistics.movements":
            assert key == str(event["payload"]["warehouse_id"])


def test_evenements_en_retard_sont_antidates():
    shop = Shop(refusal_rate=0.1, receipt_rate=0.3, seed=6, late_rate=1.0, late_minutes=10)
    now = datetime.now(timezone.utc)
    for topic, key, event in run(shop, 20):
        moment = datetime.fromisoformat(event["occurred_at"].replace("Z", "+00:00"))
        assert timedelta(minutes=9, seconds=50) <= now - moment <= timedelta(minutes=10, seconds=30)


def test_sans_retard_les_evenements_sont_recents():
    now = datetime.now(timezone.utc)
    for topic, key, event in run(Shop(0.1, 0.3, seed=6), 20):
        moment = datetime.fromisoformat(event["occurred_at"].replace("Z", "+00:00"))
        assert now - moment < timedelta(seconds=30)


def test_le_stock_de_depart_vient_de_la_base():
    stock = {product_id: (1 if product_id <= 10 else 2, product_id) for product_id in range(1, 21)}
    shop = Shop(0.1, 0.3, seed=8, initial_stock=stock)
    assert shop.stock[7] == 7
    assert shop.occupied == {1: sum(range(1, 11)), 2: sum(range(11, 21))}


def test_les_evenements_mal_formes_sont_volontaires():
    messages = run(Shop(0.0, 0.0, seed=9, bad_rate=1.0), 3)
    negative = [event for topic, key, event in messages if event["payload"].get("quantity", 0) < 0]
    unknown = [event for topic, key, event in messages if event["payload"].get("product_id") == 999]
    assert len(negative) == 3
    assert len(unknown) == 3


def test_un_panier_abandonne_ne_cree_pas_de_commande():
    messages = run(Shop(0.0, 0.0, seed=4, abandon_rate=1.0), 20)
    assert {event["type"] for topic, key, event in messages} == {"page_view", "add_to_cart"}
    for topic, key, event in messages:
        schema = json.loads((CONTRACTS / f"{topic}.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(event)
