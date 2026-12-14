from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.clients import auth_client
from app.core import events
from app.main import app
from app.repositories import order_repository
from app.security import auth
from test_orders import make_client, post


def make_shop(monkeypatch, published):
    client, world = make_client(monkeypatch)
    customers = {1: SimpleNamespace(id=1, name="Alice", user_id=None)}

    def find_customer_by_user(session, user_id):
        return next((c for c in customers.values() if c.user_id == user_id), None)

    def create_customer(session, user_id, name, email):
        customer = SimpleNamespace(id=len(customers) + 1, name=name, user_id=user_id)
        customers[customer.id] = customer
        return customer

    def get_customer(session, customer_id):
        return customers.get(customer_id)

    for function in (find_customer_by_user, create_customer, get_customer):
        monkeypatch.setattr(order_repository, function.__name__, function)
    monkeypatch.setattr(auth_client, "get_profile", lambda token: {"name": "Nina", "email": "nina@example.com"})
    monkeypatch.setattr(events, "publish", lambda *args, **kwargs: published.append((args, kwargs)))
    return client, world, customers


def connect(monkeypatch, user_id, role="customer"):
    monkeypatch.setattr(auth, "identify", lambda *args: auth.Caller(str(user_id), [role], "jeton"))


def order(client, key="c1", **body):
    body = {"items": [{"product_id": 1, "quantity": 1}], **body}
    return client.post("/v1/orders", json=body, headers={"Idempotency-Key": key, "X-Session-Id": "s-123456"})


def test_le_client_commande_pour_lui_meme(monkeypatch):
    published = []
    client, world, customers = make_shop(monkeypatch, published)
    connect(monkeypatch, 7)
    response = order(client)
    assert response.status_code == 201
    assert response.json()["customer_id"] == 2
    assert response.json()["customer_name"] == "Nina"
    created = next(args for args, kwargs in published if args[2] == "order.created")
    assert created[3]["session_id"] == "s-123456"
    assert order(client, key="c2").json()["customer_id"] == 2
    assert len(customers) == 2


def test_le_client_ne_commande_pas_au_nom_d_un_autre(monkeypatch):
    client, world, customers = make_shop(monkeypatch, [])
    connect(monkeypatch, 7)
    assert order(client, customer_id=1).status_code == 403
    assert not world.orders


def test_le_client_ne_lit_que_ses_commandes(monkeypatch):
    client, world, customers = make_shop(monkeypatch, [])
    connect(monkeypatch, 99, "admin")
    assert post(client).status_code == 201
    connect(monkeypatch, 7)
    assert client.get("/v1/orders").json() == []
    assert client.get("/v1/orders/1").status_code == 404
    assert order(client).status_code == 201
    assert [o["id"] for o in client.get("/v1/orders").json()] == [2]
    assert client.get("/v1/orders/2").status_code == 200
    assert client.get("/v1/orders/1").status_code == 404


def test_la_cle_d_idempotence_d_un_autre_ne_revele_rien(monkeypatch):
    client, world, customers = make_shop(monkeypatch, [])
    connect(monkeypatch, 7)
    assert order(client).status_code == 201
    connect(monkeypatch, 8)
    assert order(client).status_code == 409


def test_l_admin_doit_indiquer_le_client(monkeypatch):
    client, world, customers = make_shop(monkeypatch, [])
    connect(monkeypatch, 99, "admin")
    assert order(client).status_code == 422


def test_les_clics_de_la_boutique_partent_dans_clickstream(monkeypatch):
    published = []
    monkeypatch.setattr(events, "publish", lambda *args, **kwargs: published.append((args, kwargs)))
    body = {"type": "add_to_cart", "session_id": "s-123456", "product_id": 1, "quantity": 2}
    assert TestClient(app).post("/v1/shop/events", json=body).status_code == 202
    args, kwargs = published[0]
    assert args[:3] == ("clickstream", "s-123456", "add_to_cart")
    assert kwargs == {"source": "shop"}


def test_un_clic_mal_forme_est_refuse(monkeypatch):
    published = []
    monkeypatch.setattr(events, "publish", lambda *args, **kwargs: published.append(args))
    for body in (
        {"type": "add_to_cart", "session_id": "s-123456"},
        {"type": "page_view", "session_id": "intrus", "page": "home"},
        {"type": "page_view", "session_id": "s-123456", "page": "home", "source": "generator"},
    ):
        assert TestClient(app).post("/v1/shop/events", json=body).status_code == 422
    assert not published
