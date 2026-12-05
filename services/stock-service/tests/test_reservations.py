from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.database import get_session
from app.main import app
from app.repositories import reservation_repository, stock_repository


class FakeDatabase:
    def __init__(self):
        self.stock = {2: 3, 3: 30}
        self.reservations = {}
        self.items = {}
        self.save()

    def save(self):
        self.saved = (dict(self.stock), {k: v.status for k, v in self.reservations.items()})

    def commit(self):
        self.save()

    def rollback(self):
        stock, statuses = self.saved
        self.stock = dict(stock)
        self.reservations = {k: SimpleNamespace(order_id=k, status=v) for k, v in statuses.items()}
        self.items = {k: v for k, v in self.items.items() if k in statuses}


def make_client(monkeypatch):
    db = FakeDatabase()

    def get_stock(session, product_id):
        return db.stock.get(product_id)

    def get(session, order_id):
        return db.reservations.get(order_id)

    def list_items(session, order_id):
        return db.items[order_id]

    def create(session, order_id, items):
        db.reservations[order_id] = SimpleNamespace(order_id=order_id, status="reserved")
        db.items[order_id] = list(items)

    def decrement(session, product_id, quantity):
        if db.stock[product_id] < quantity:
            return False
        db.stock[product_id] -= quantity
        return True

    def increment(session, product_id, quantity):
        db.stock[product_id] += quantity

    def mark_released(session, order_id):
        if db.reservations[order_id].status != "reserved":
            return False
        db.reservations[order_id].status = "released"
        return True

    app.dependency_overrides[get_session] = lambda: db
    monkeypatch.setattr(stock_repository, "get_by_product_id", get_stock)
    for function in (get, list_items, create, decrement, increment, mark_released):
        monkeypatch.setattr(reservation_repository, function.__name__, function)
    return TestClient(app), db


def order(order_id, *lines):
    return {"order_id": order_id, "items": [{"product_id": p, "quantity": q} for p, q in lines]}


def test_reservation_creee_puis_rejouee(monkeypatch):
    client, db = make_client(monkeypatch)
    first = client.post("/v1/reservations", json=order(42, (2, 2)))
    second = client.post("/v1/reservations", json=order(42, (2, 2)))
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json() == first.json()
    assert db.stock[2] == 1


def test_stock_insuffisant_ne_reserve_rien(monkeypatch):
    client, db = make_client(monkeypatch)
    response = client.post("/v1/reservations", json=order(42, (2, 2), (3, 50)))
    assert response.status_code == 409
    assert response.json()["code"] == "INSUFFICIENT_STOCK"
    assert db.stock == {2: 3, 3: 30}
    assert db.reservations == {}


def test_produit_inconnu_renvoie_404(monkeypatch):
    client, db = make_client(monkeypatch)
    response = client.post("/v1/reservations", json=order(42, (77, 1)))
    assert response.status_code == 404
    assert response.json()["code"] == "STOCK_NOT_FOUND"
    assert db.reservations == {}


def test_produit_en_double_renvoie_422(monkeypatch):
    client, db = make_client(monkeypatch)
    response = client.post("/v1/reservations", json=order(42, (2, 1), (2, 1)))
    assert response.status_code == 422
    assert db.stock[2] == 3


def test_release_rend_le_stock_une_seule_fois(monkeypatch):
    client, db = make_client(monkeypatch)
    client.post("/v1/reservations", json=order(42, (2, 2)))
    first = client.post("/v1/reservations/42/release")
    second = client.post("/v1/reservations/42/release")
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["status"] == "released"
    assert db.stock[2] == 3


def test_release_inconnue_renvoie_404(monkeypatch):
    client, db = make_client(monkeypatch)
    response = client.post("/v1/reservations/999/release")
    assert response.status_code == 404
    assert response.json()["code"] == "RESERVATION_NOT_FOUND"
