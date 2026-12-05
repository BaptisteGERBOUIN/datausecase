from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.database import get_session
from app.main import app
from app.repositories import payment_repository


def make_client(monkeypatch):
    payments = {}

    def get_by_order_id(session, order_id):
        return payments.get(order_id)

    def add(session, order_id, amount_cents, status):
        payments[order_id] = SimpleNamespace(order_id=order_id, amount_cents=amount_cents, status=status)

    app.dependency_overrides[get_session] = lambda: SimpleNamespace(commit=lambda: None)
    monkeypatch.setattr(payment_repository, "get_by_order_id", get_by_order_id)
    monkeypatch.setattr(payment_repository, "add", add)
    return TestClient(app), payments


def pay(client, order_id, amount_cents):
    return client.post("/v1/payments", json={"order_id": order_id, "amount_cents": amount_cents})


def test_paiement_a_200_euros_accepte(monkeypatch):
    client, _ = make_client(monkeypatch)
    response = pay(client, 1, 20000)
    assert response.status_code == 201
    assert response.json()["status"] == "accepted"


def test_paiement_au_dessus_de_200_euros_refuse(monkeypatch):
    client, _ = make_client(monkeypatch)
    response = pay(client, 1, 20001)
    assert response.status_code == 201
    assert response.json()["status"] == "refused"


def test_rejeu_ne_cree_pas_de_second_paiement(monkeypatch):
    client, payments = make_client(monkeypatch)
    pay(client, 1, 5000)
    response = pay(client, 1, 5000)
    assert response.status_code == 200
    assert len(payments) == 1


def test_meme_commande_autre_montant_renvoie_409(monkeypatch):
    client, _ = make_client(monkeypatch)
    pay(client, 1, 5000)
    response = pay(client, 1, 6000)
    assert response.status_code == 409
    assert response.json()["code"] == "PAYMENT_CONFLICT"


def test_paiement_inconnu_renvoie_404(monkeypatch):
    client, _ = make_client(monkeypatch)
    response = client.get("/v1/payments/999")
    assert response.status_code == 404


def test_montant_negatif_renvoie_422(monkeypatch):
    client, _ = make_client(monkeypatch)
    assert pay(client, 1, -1).status_code == 422
