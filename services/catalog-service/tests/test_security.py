from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services import catalog_service

SECRET = "cle-de-test-suffisamment-longue-pour-hs256"
API_KEY = "cle-api-de-test"
ROLES = ["admin", "catalog_manager", "analyst", "logistics", "service_account", "customer"]


@pytest.fixture(autouse=True)
def secrets_de_test(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", SECRET)
    monkeypatch.setattr(settings, "orders_api_key", API_KEY)


def bearer(role, minutes=15, token_type="access"):
    claims = {"sub": "1", "type": token_type, "iss": "market-auth", "roles": [role],
              "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return {"Authorization": "Bearer " + jwt.encode(claims, SECRET, algorithm="HS256")}

READ = "{ products { name } }"
WRITE = "mutation { archiveProduct(productId: 1) { name } }"


@pytest.fixture
def client(monkeypatch):
    document = {"product_id": 1, "name": "Casque", "category": "casque", "price_cents": 100,
                "status": "active", "attributes": {}}
    monkeypatch.setattr(catalog_service, "list_products", lambda *args: [document])
    monkeypatch.setattr(catalog_service, "archive_product", lambda *args: document)
    monkeypatch.setattr("app.routers.graphql.get_collection", lambda: None)
    return TestClient(app)


def code(client, query, headers):
    errors = client.post("/v1/graphql", json={"query": query}, headers=headers).json().get("errors")
    return errors[0]["extensions"]["code"] if errors else None


def test_lecture_ouverte_aux_six_roles(client):
    for role in ROLES:
        assert code(client, READ, bearer(role)) is None


def test_mutation_reservee_a_admin_et_catalogue(client):
    for role in ROLES:
        expected = None if role in ("admin", "catalog_manager") else "FORBIDDEN"
        assert code(client, WRITE, bearer(role)) == expected, role


def test_sans_jeton_valide(client):
    for headers in ({}, bearer("admin", minutes=-1), {"X-API-Key": "mauvaise-cle"}):
        assert code(client, READ, headers) == "UNAUTHENTICATED"
        assert code(client, WRITE, headers) == "UNAUTHENTICATED"


def test_compte_technique_lit_mais_n_ecrit_pas(client):
    assert code(client, READ, {"X-API-Key": API_KEY}) is None
    assert code(client, WRITE, {"X-API-Key": API_KEY}) == "FORBIDDEN"
