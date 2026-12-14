from datetime import timedelta
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.database import get_session
from app.main import app
from app.repositories import user_repository
from app.security import passwords, tokens

PASSWORD = "un-mot-de-passe-de-test"


@pytest.fixture
def users(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "cle-de-test-suffisamment-longue-pour-hs256")
    user = SimpleNamespace(
        id=3, email="lea@market.example", password_hash=passwords.hash_password(PASSWORD), is_active=True, name="Léa")

    def find_by_email(session, email):
        return user if email == user.email else None

    def get(session, user_id):
        return user if user_id == user.id else None

    def list_roles(session, user_id):
        return ["analyst"]

    for function in (find_by_email, get, list_roles):
        monkeypatch.setattr(user_repository, function.__name__, function)
    app.dependency_overrides[get_session] = lambda: None
    return user


def login(email="lea@market.example", password=PASSWORD):
    return TestClient(app).post("/v1/auth/login", json={"email": email, "password": password})


def refresh(token):
    return TestClient(app).post("/v1/auth/refresh", json={"refresh_token": token})


def test_connexion_donne_un_jeton_de_15_minutes(users):
    response = login()
    assert response.status_code == 200
    claims = tokens.read_token(response.json()["access_token"], "access")
    assert claims["sub"] == "3"
    assert claims["roles"] == ["analyst"]
    assert claims["exp"] - claims["iat"] == 900
    assert "email" not in claims


def test_mauvais_mot_de_passe_et_email_inconnu_meme_reponse(users):
    wrong = login(password="faux")
    unknown = login(email="personne@market.example")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_compte_desactive(users):
    users.is_active = False
    assert login().status_code == 401


def test_renouvellement(users):
    first = login().json()
    response = refresh(first["refresh_token"])
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_un_jeton_d_acces_ne_renouvelle_pas(users):
    response = refresh(login().json()["access_token"])
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_TOKEN"


def test_jeton_expire(users):
    expired = tokens.create_token(3, "refresh", timedelta(seconds=-1))
    assert refresh(expired).status_code == 401


def test_jeton_signe_avec_une_autre_cle(users):
    forged = jwt.encode(
        {"sub": "3", "type": "access", "iss": "market-auth", "roles": ["admin"], "exp": 4102444800},
        "une-autre-cle-que-celle-du-service-auth", algorithm="HS256")
    with pytest.raises(jwt.InvalidSignatureError):
        tokens.read_token(forged, "access")


def test_le_hachage_est_sale(users):
    first = passwords.hash_password(PASSWORD)
    second = passwords.hash_password(PASSWORD)
    assert PASSWORD not in first
    assert first != second
    assert passwords.verify_password(PASSWORD, first)
    assert passwords.verify_password(PASSWORD, second)
