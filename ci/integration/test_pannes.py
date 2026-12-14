import time

import pytest

from plateforme import alert_for, compose, order, stock, wait_until

pytestmark = pytest.mark.panne


@pytest.fixture
def arrete():
    stopped = []

    def stop(service):
        compose("stop", service)
        stopped.append(service)

    yield stop
    for service in stopped:
        compose("start", service)
    if stopped:
        compose("up", "-d", "--wait", "--no-deps", *stopped)


def circuits() -> str:
    code = "import urllib.request; print(urllib.request.urlopen('http://localhost:8001/health').read().decode())"
    return "".join(compose("exec", "-T", name, "python", "-c", code) for name in ("orders-service", "orders-service-2"))


def test_paiement_en_panne_le_stock_est_rendu_et_le_circuit_s_ouvre(admin, client, cheap, arrete):
    before = stock(admin, cheap["productId"])["quantity"]
    arrete("payment-service")
    bodies = [order(client, cheap["productId"]).json() for _ in range(6)]
    assert {body["status"] for body in bodies} == {"paiement_echec"}
    assert {body["failure_reason"] for body in bodies} == {"PAYMENT_UNAVAILABLE"}
    assert stock(admin, cheap["productId"])["quantity"] == before
    assert '"payment":"open"' in circuits()
    time.sleep(16)


def test_spark_arrete_puis_relance_aucune_alerte_perdue(admin, client, expensive, arrete):
    arrete("spark-streaming")
    missed = order(client, expensive["productId"]).json()
    assert missed["status"] == "paiement_echec"
    assert not alert_for(admin, missed["id"])
    started = time.monotonic()
    compose("start", "spark-streaming")
    wait_until(lambda: alert_for(admin, missed["id"]), limit=120)
    print(f"reprise de Spark : alerte retrouvée en {time.monotonic() - started:.0f} s")


def test_un_broker_kafka_en_moins_le_flux_continue(admin, client, expensive, arrete):
    arrete("kafka-2")
    body = order(client, expensive["productId"]).json()
    wait_until(lambda: alert_for(admin, body["id"]), limit=90, pause=3)
