from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.database import get_session
from app.main import app
from app.repositories import user_repository
from app.security import auth as security
from app.security import tokens

REAL_IDENTIFY = security.identify


class FakeSession:
    def commit(self):
        pass

    def rollback(self):
        pass


@pytest.fixture
def accounts(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "cle-de-test-suffisamment-longue-pour-hs256")
    users, roles = {}, {}

    def find_by_email(session, email):
        return next((user for user in users.values() if user.email == email), None)

    def get(session, user_id):
        return users.get(user_id)

    def create(session, email, password_hash, name=None):
        user = SimpleNamespace(id=len(users) + 1, email=email, password_hash=password_hash, is_active=True, name=name)
        users[user.id] = user
        return user

    def add_role(session, user_id, role):
        roles.setdefault(user_id, []).append(role)

    def list_roles(session, user_id):
        return roles.get(user_id, [])

    for function in (find_by_email, get, create, add_role, list_roles):
        monkeypatch.setattr(user_repository, function.__name__, function)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: FakeSession())
    return users


def register(**changes):
    body = {"name": "Nina", "email": "Nina@Example.com", "password": "mot-de-passe-long", **changes}
    return TestClient(app).post("/v1/auth/register", json=body)


def test_l_inscription_donne_toujours_le_role_customer(accounts):
    response = register(roles=["admin"])
    assert response.status_code == 201
    claims = tokens.read_token(response.json()["access_token"], "access")
    assert claims["roles"] == ["customer"]
    assert accounts[1].email == "nina@example.com"
    assert accounts[1].password_hash != "mot-de-passe-long"


def test_email_deja_utilise(accounts):
    register()
    assert register().status_code == 409


def test_mot_de_passe_trop_court(accounts):
    assert register(password="court").status_code == 422


def test_le_profil_vient_du_jeton(accounts, monkeypatch):
    monkeypatch.setattr(security, "identify", REAL_IDENTIFY)
    token = register().json()["access_token"]
    response = TestClient(app).get("/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.json() == {"id": 1, "email": "nina@example.com", "name": "Nina", "roles": ["customer"]}
    assert TestClient(app).get("/v1/auth/me").status_code == 401
