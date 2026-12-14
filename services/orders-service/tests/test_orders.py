from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.clients import catalog_client, payment_client, stock_client
from app.core.database import get_session
from app.core.resilience import DependencyUnavailable
from app.main import app
from app.repositories import order_repository
from app.services import recovery

PRICES = {1: 24990, 3: 990}


class FakeSession:
    def commit(self):
        pass

    def rollback(self):
        pass


class World:
    def __init__(self):
        self.orders = {}
        self.items = {}
        self.calls = []
        self.payment = "accepted"
        self.down = set()
        self.stock_refusal = None

    def check(self, name):
        if name in self.down:
            raise DependencyUnavailable(name, "ReadTimeout")


def make_client(monkeypatch):
    world = World()

    def create(session, customer_id, key, total_cents, lines):
        order = SimpleNamespace(
            id=len(world.orders) + 1, customer_id=customer_id, idempotency_key=key, status="en_attente",
            total_cents=total_cents, failure_reason=None, created_at=datetime.now(timezone.utc),
        )
        world.orders[order.id] = order
        world.items[order.id] = [SimpleNamespace(**line) for line in lines]
        return order

    def get_customer(session, customer_id):
        return SimpleNamespace(id=1, name="Alice") if customer_id == 1 else None

    def get(session, order_id):
        return world.orders.get(order_id)

    def find_by_key(session, key):
        return next((o for o in world.orders.values() if o.idempotency_key == key), None)

    def list_items(session, order_id):
        return world.items[order_id]

    def list_recent(session, status, limit, product_id=None, customer_id=None):
        found = [o for o in world.orders.values() if customer_id in (None, o.customer_id)]
        return found[::-1][:limit]

    def customers_by_id(session, customer_ids):
        return {customer_id: order_repository.get_customer(session, customer_id) for customer_id in customer_ids}

    def items_by_order(session, order_ids):
        return {order_id: world.items[order_id] for order_id in order_ids}

    def list_to_recover(session, stale_before):
        return [o for o in world.orders.values() if o.status == "compensation_en_attente"]

    for function in (create, get_customer, get, find_by_key, list_items, list_recent, list_to_recover,
                     customers_by_id, items_by_order):
        monkeypatch.setattr(order_repository, function.__name__, function)

    def get_product(product_id):
        world.check("catalog")
        if product_id not in PRICES:
            return None
        return {"name": f"Produit {product_id}", "priceCents": PRICES[product_id], "status": "ACTIVE"}

    def reserve(order_id, lines):
        world.calls.append("reserve")
        world.check("stock")
        if world.stock_refusal:
            raise stock_client.StockRefused(world.stock_refusal)
        return "reserved"

    def release(order_id):
        world.calls.append("release")
        world.check("release")

    def pay(order_id, amount_cents):
        world.calls.append("pay")
        world.check("payment")
        return world.payment

    monkeypatch.setattr(catalog_client, "get_product", get_product)
    monkeypatch.setattr(stock_client, "reserve", reserve)
    monkeypatch.setattr(stock_client, "release", release)
    monkeypatch.setattr(payment_client, "pay", pay)
    app.dependency_overrides[get_session] = FakeSession
    return TestClient(app), world


def post(client, key="k1", product_id=1, quantity=1):
    body = {"customer_id": 1, "items": [{"product_id": product_id, "quantity": quantity}]}
    return client.post("/v1/orders", json=body, headers={"Idempotency-Key": key})


def test_commande_payee(monkeypatch):
    client, world = make_client(monkeypatch)
    response = post(client, quantity=2)
    assert response.status_code == 201
    assert response.json()["status"] == "payee"
    assert response.json()["total_cents"] == 49980
    assert response.json()["reference"] == "CMD-000001"
    assert world.calls == ["reserve", "pay"]


def test_paiement_refuse_rend_le_stock(monkeypatch):
    client, world = make_client(monkeypatch)
    world.payment = "refused"
    body = post(client).json()
    assert body["status"] == "paiement_echec"
    assert body["failure_reason"] == "PAYMENT_REFUSED"
    assert world.calls == ["reserve", "pay", "release"]


def test_paiement_en_panne_rend_le_stock(monkeypatch):
    client, world = make_client(monkeypatch)
    world.down = {"payment"}
    body = post(client).json()
    assert body["status"] == "paiement_echec"
    assert body["failure_reason"] == "PAYMENT_UNAVAILABLE"
    assert world.calls == ["reserve", "pay", "release"]


def test_stock_insuffisant_annule_sans_payer(monkeypatch):
    client, world = make_client(monkeypatch)
    world.stock_refusal = "INSUFFICIENT_STOCK"
    body = post(client).json()
    assert body["status"] == "annulee"
    assert world.calls == ["reserve"]


def test_compensation_en_attente_puis_reprise(monkeypatch):
    client, world = make_client(monkeypatch)
    world.payment = "refused"
    world.down = {"release"}
    assert post(client).json()["status"] == "compensation_en_attente"
    world.down = set()
    assert recovery.recover(FakeSession()) == 1
    assert world.orders[1].status == "paiement_echec"


def test_meme_cle_ne_cree_qu_une_commande(monkeypatch):
    client, world = make_client(monkeypatch)
    first = post(client)
    second = post(client)
    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["id"] == first.json()["id"]
    assert world.calls == ["reserve", "pay"]


def test_meme_cle_autre_contenu_refusee(monkeypatch):
    client, world = make_client(monkeypatch)
    post(client)
    response = post(client, quantity=3)
    assert response.status_code == 409
    assert response.json()["code"] == "IDEMPOTENCY_CONFLICT"


def test_cle_obligatoire(monkeypatch):
    client, world = make_client(monkeypatch)
    response = client.post("/v1/orders", json={"customer_id": 1, "items": [{"product_id": 1, "quantity": 1}]})
    assert response.status_code == 422


def test_produit_inconnu(monkeypatch):
    client, world = make_client(monkeypatch)
    response = post(client, product_id=99)
    assert response.status_code == 404
    assert world.orders == {}


def test_catalogue_en_panne(monkeypatch):
    client, world = make_client(monkeypatch)
    world.down = {"catalog"}
    response = post(client)
    assert response.status_code == 503
    assert response.json()["code"] == "DEPENDENCY_UNAVAILABLE"
    assert world.orders == {}


def test_lecture_sans_catalogue(monkeypatch):
    client, world = make_client(monkeypatch)
    post(client)
    assert client.get("/v1/orders/1").json()["items"][0]["product_name"] == "Produit 1"
    world.down = {"catalog"}
    response = client.get("/v1/orders/1")
    assert response.status_code == 200
    assert response.json()["items"][0]["product_name"] is None
    assert len(client.get("/v1/orders").json()) == 1


def test_une_commande_payee_est_preparee_puis_livree(monkeypatch):
    client, world = make_client(monkeypatch)
    post(client)
    assert client.patch("/v1/orders/1/status", json={"status": "livree"}).json()["code"] == "INVALID_TRANSITION"
    assert client.patch("/v1/orders/1/status", json={"status": "en_preparation"}).json()["status"] == "en_preparation"
    assert client.patch("/v1/orders/1/status", json={"status": "livree"}).json()["status"] == "livree"


def test_une_commande_refusee_ne_peut_pas_etre_preparee(monkeypatch):
    client, world = make_client(monkeypatch)
    world.payment = "refused"
    post(client)
    assert client.patch("/v1/orders/1/status", json={"status": "en_preparation"}).status_code == 409
