from fastapi.testclient import TestClient

from app.core.database import get_session
from app.main import app
from app.repositories import stock_repository, warehouse_repository


class FakeSession:
    def __init__(self):
        self.committed = False

    def commit(self):
        self.committed = True


def make_client(monkeypatch):
    session = FakeSession()
    writes = []

    def fake_exists(session, warehouse_id):
        return warehouse_id in (1, 2)

    def fake_upsert(session, product_id, warehouse_id, quantity):
        writes.append((product_id, warehouse_id, quantity))

    app.dependency_overrides[get_session] = lambda: session
    monkeypatch.setattr(warehouse_repository, "exists", fake_exists)
    monkeypatch.setattr(stock_repository, "upsert", fake_upsert)
    return TestClient(app), session, writes


def test_put_ecrit_le_stock_et_valide(monkeypatch):
    client, session, writes = make_client(monkeypatch)
    response = client.put("/v1/inventory/5", json={"warehouse_id": 1, "quantity": 26})
    assert response.status_code == 200
    assert response.json() == {"product_id": 5, "warehouse_id": 1, "quantity": 26}
    assert writes == [(5, 1, 26)]
    assert session.committed


def test_put_quantite_zero_acceptee(monkeypatch):
    client, session, writes = make_client(monkeypatch)
    response = client.put("/v1/inventory/5", json={"warehouse_id": 1, "quantity": 0})
    assert response.status_code == 200
    assert writes == [(5, 1, 0)]


def test_put_entrepot_inconnu_renvoie_404_sans_rien_ecrire(monkeypatch):
    client, session, writes = make_client(monkeypatch)
    response = client.put("/v1/inventory/5", json={"warehouse_id": 99, "quantity": 1})
    assert response.status_code == 404
    assert response.json()["code"] == "WAREHOUSE_NOT_FOUND"
    assert writes == []
    assert not session.committed


def test_put_quantite_negative_renvoie_422_sans_rien_ecrire(monkeypatch):
    client, session, writes = make_client(monkeypatch)
    response = client.put("/v1/inventory/5", json={"warehouse_id": 1, "quantity": -1})
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert writes == []
