from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.clients import stock_client
from app.core.config import settings
from app.main import app
from app.core.database import get_session

SECRET = "cle-de-test-suffisamment-longue-pour-hs256"
API_KEY = "cle-api-de-test"
ROLES = ["admin", "catalog_manager", "analyst", "logistics", "service_account", "customer"]


@pytest.fixture(autouse=True)
def secrets_de_test(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", SECRET)


def bearer(role, minutes=15, token_type="access"):
    claims = {"sub": "1", "type": token_type, "iss": "market-auth", "roles": [role],
              "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return {"Authorization": "Bearer " + jwt.encode(claims, SECRET, algorithm="HS256")}

MATRIX = [
    ("GET", "/v1/orders", ["admin", "analyst", "logistics", "service_account", "customer"]),
    ("GET", "/v1/orders/1", ["admin", "analyst", "logistics", "service_account", "customer"]),
    ("POST", "/v1/orders", ["admin", "service_account", "customer"]),
    ("PATCH", "/v1/orders/1/status", ["admin", "logistics"]),
]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: None)
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("method, path, allowed", MATRIX)
def test_matrice_des_droits(client, method, path, allowed):
    for role in ROLES:
        status = client.request(method, path, headers=bearer(role)).status_code
        if role in allowed:
            assert status not in (401, 403), role
        else:
            assert status == 403, role


@pytest.mark.parametrize("method, path, allowed", MATRIX)
def test_sans_jeton_valide(client, method, path, allowed):
    for headers in ({}, bearer("admin", minutes=-1), bearer("admin", token_type="refresh"),
                    {"Authorization": "Bearer faux"}):
        assert client.request(method, path, headers=headers).status_code == 401


def test_les_appels_sortants_portent_la_cle():
    assert "x-api-key" in stock_client.client.http.headers


def test_la_cle_du_catalogue_permet_seulement_de_lire(client, monkeypatch):
    monkeypatch.setattr(settings, "catalog_api_key", API_KEY)
    headers = {"X-API-Key": API_KEY}
    assert client.get("/v1/orders", headers=headers).status_code not in (401, 403)
    assert client.patch("/v1/orders/1/status", headers=headers, json={"status": "livree"}).status_code == 403
    assert client.get("/v1/orders", headers={"X-API-Key": "faux"}).status_code == 401
