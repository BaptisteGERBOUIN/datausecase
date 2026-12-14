from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient

from app.clients import lake, upstream
from app.core.config import settings
from app.main import app

SECRET = "cle-de-test-suffisamment-longue-pour-hs256"
ROLES = ["admin", "catalog_manager", "analyst", "logistics", "service_account"]
MATRIX = [
    ("/v1/dashboard/summary", ["admin", "catalog_manager", "analyst", "logistics"]),
    ("/v1/dashboard/logistics", ["admin", "analyst", "logistics"]),
    ("/v1/dashboard/health", ["admin", "catalog_manager", "analyst", "logistics"]),
]


def bearer(role):
    claims = {"sub": "1", "type": "access", "iss": "market-auth", "roles": [role],
              "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}
    return {"Authorization": "Bearer " + jwt.encode(claims, SECRET, algorithm="HS256")}


def down(*args):
    raise upstream.UpstreamError("panne")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", SECRET)
    monkeypatch.setattr(upstream, "inventory", lambda token: [
        {"product_id": 1, "warehouse_id": 1, "quantity": 0},
        {"product_id": 2, "warehouse_id": 1, "quantity": 3},
        {"product_id": 3, "warehouse_id": 2, "quantity": 40},
        {"product_id": 99, "warehouse_id": 2, "quantity": 0},
    ])
    monkeypatch.setattr(upstream, "product_names", lambda token: {1: "Casque", 2: "Souris", 3: "Câble"})
    monkeypatch.setattr(upstream, "warehouses", lambda token: [
        {"id": 1, "name": "Nord", "capacity_units": 100, "used_units": 93},
        {"id": 2, "name": "Sud", "capacity_units": 200, "used_units": 170},
    ])
    monkeypatch.setattr(upstream, "prometheus", lambda expression: [])
    monkeypatch.setattr(lake, "logistics", lambda: None)
    return TestClient(app)


@pytest.mark.parametrize("path, allowed", MATRIX)
def test_matrice_des_droits(client, path, allowed):
    assert client.get(path).status_code == 401
    for role in ROLES:
        assert client.get(path, headers=bearer(role)).status_code == (200 if role in allowed else 403), role


def test_stock_et_ruptures(client):
    stock = client.get("/v1/dashboard/summary", headers=bearer("admin")).json()["stock"]
    assert stock["products"] == 3
    assert stock["out_of_stock_rate"] == 33.3
    assert [row["name"] for row in stock["low_stock"]] == ["Casque", "Souris"]


def test_la_vue_d_ensemble_survit_a_la_panne_du_stock(client, monkeypatch):
    monkeypatch.setattr(upstream, "inventory", down)
    response = client.get("/v1/dashboard/summary", headers=bearer("admin"))
    assert response.status_code == 200
    assert response.json()["stock"] is None


def test_statut_des_entrepots(client):
    body = client.get("/v1/dashboard/logistics", headers=bearer("logistics")).json()
    assert [(w["fill_percent"], w["status"]) for w in body["warehouses"]] == [(93.0, "alerte"), (85.0, "saturation_proche")]
    assert body["lake"] is None


def sample(value, **labels):
    return {"metric": labels, "value": [0, str(value)]}


def test_sante_ok_degrade_et_panne(client, monkeypatch):
    def prometheus(expression):
        if expression == "sum by (service) (up)":
            names = ["kong", "orders-service", "catalog-service", "stock-service", "auth-service", "kafka", "spark-streaming"]
            return [sample(1, service=name) for name in names] + [sample(0, service="payment-service")]
        if expression.startswith("sum by (service) (rate(http_requests_total[") :
            return [sample(10, service="orders-service"), sample(10, service="catalog-service")]
        if 'status=~"5.."' in expression:
            return [sample(2, service="orders-service")]
        if expression == "streaming_consumer_lag":
            return [sample(5000)]
        if expression.startswith("histogram_quantile") and "kong" in expression:
            return [sample("NaN")]
        return []

    monkeypatch.setattr(upstream, "prometheus", prometheus)
    body = client.get("/v1/dashboard/health", headers=bearer("admin")).json()
    statuses = {item["name"]: item["status"] for item in body}
    assert statuses["Commandes"] == "degrade"
    assert statuses["Catalogue"] == "ok"
    assert statuses["Paiement"] == "panne"
    assert statuses["Pipeline Kafka"] == "degrade"
    assert statuses["API gateway"] == "ok"


def test_sante_inconnue_si_prometheus_ne_repond_pas(client, monkeypatch):
    monkeypatch.setattr(upstream, "prometheus", down)
    body = client.get("/v1/dashboard/health", headers=bearer("admin")).json()
    assert {item["status"] for item in body} == {"inconnu"}


def test_le_contrat_et_le_service_ont_les_memes_chemins():
    contract = (Path(__file__).resolve().parents[3] / "contracts" / "openapi" / "dashboard-api.yaml").read_text(encoding="utf-8")
    for path in app.openapi()["paths"]:
        assert f"\n  {path}:" in contract, path


def test_un_broker_kafka_manquant_degrade_le_pipeline(client, monkeypatch):
    def prometheus(expression):
        if expression == "sum by (service) (up)":
            return [sample(1, service="kafka"), sample(1, service="spark-streaming")]
        if expression == "kafka_brokers":
            return [sample(2)]
        return []

    monkeypatch.setattr(upstream, "prometheus", prometheus)
    body = client.get("/v1/dashboard/health", headers=bearer("admin")).json()
    pipeline = next(item for item in body if item["name"] == "Pipeline Kafka")
    assert (pipeline["status"], pipeline["detail"]) == ("degrade", "2 brokers sur 3")


def test_un_exemplaire_en_moins_degrade_sans_panne(client, monkeypatch):
    def prometheus(expression):
        if expression == "sum by (service) (up)":
            return [sample(1, service="orders-service")]
        if expression == "count by (service) (up)":
            return [sample(2, service="orders-service")]
        return []

    monkeypatch.setattr(upstream, "prometheus", prometheus)
    body = client.get("/v1/dashboard/health", headers=bearer("admin")).json()
    orders = next(item for item in body if item["name"] == "Commandes")
    assert (orders["status"], orders["detail"]) == ("degrade", "1 exemplaire sur 2")
