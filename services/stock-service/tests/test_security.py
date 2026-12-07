from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.core.database import get_session

SECRET = "cle-de-test-suffisamment-longue-pour-hs256"
API_KEY = "cle-api-de-test"
ROLES = ["admin", "catalog_manager", "analyst", "logistics", "service_account"]


@pytest.fixture(autouse=True)
def secrets_de_test(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", SECRET)
    monkeypatch.setattr(settings, "orders_api_key", API_KEY)


def bearer(role, minutes=15, token_type="access"):
    claims = {"sub": "1", "type": token_type, "iss": "market-auth", "roles": [role],
              "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return {"Authorization": "Bearer " + jwt.encode(claims, SECRET, algorithm="HS256")}

EVERY_READER = ["admin", "catalog_manager", "analyst", "logistics", "service_account"]
MATRIX = [
    ("GET", "/v1/warehouses", ["admin", "analyst", "logistics"]),
    ("GET", "/v1/inventory", EVERY_READER),
    ("GET", "/v1/inventory/1", EVERY_READER),
    ("PUT", "/v1/inventory/1", ["admin", "logistics", "service_account"]),
    ("POST", "/v1/reservations", ["admin", "service_account"]),
    ("POST", "/v1/reservations/1/release", ["admin", "service_account"]),
]
KEY_CALL = ("POST", "/v1/reservations/1/release")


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


def test_compte_technique(client):
    assert client.request(*KEY_CALL, headers={"X-API-Key": API_KEY}).status_code not in (401, 403)
    assert client.request(*KEY_CALL, headers={"X-API-Key": "mauvaise-cle"}).status_code == 401
