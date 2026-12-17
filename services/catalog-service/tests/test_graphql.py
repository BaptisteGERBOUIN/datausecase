from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from graphql import build_schema, find_breaking_changes

from app.clients import orders_client
from app.core.config import settings
from app.main import app
from app.repositories import product_repository
from app.routers import graphql

CONTRACT = Path(__file__).resolve().parents[3] / "contracts" / "graphql" / "catalog.graphql"


@pytest.fixture
def client(monkeypatch):
    products = {
        1: {"product_id": 1, "name": "Casque", "category": "casque", "price_cents": 24990, "status": "active",
            "attributes": {"autonomie_h": 30}},
    }

    def find_all(collection, category, include_inactive, search=None):
        found = [p for p in products.values() if include_inactive or p["status"] == "active"]
        if search:
            found = [p for p in found if search.lower() in p["name"].lower()]
        return found

    def find_by_id(collection, product_id):
        return products.get(product_id)

    def last_product_id(collection):
        return max(products)

    def insert(collection, product):
        products[product["product_id"]] = product

    def update(collection, product_id, changes):
        if product_id not in products:
            return None
        products[product_id].update(changes)
        return products[product_id]

    def delete(collection, product_id):
        del products[product_id]

    for function in (find_all, find_by_id, last_product_id, insert, update, delete):
        monkeypatch.setattr(product_repository, function.__name__, function)
    monkeypatch.setattr(graphql, "get_collection", lambda: None)
    return TestClient(app)


def run(client, query):
    return client.post("/v1/graphql", json={"query": query}).json()


def test_le_client_ne_recoit_que_les_champs_demandes(client):
    body = run(client, "{ product(productId: 1) { name priceCents } }")
    assert body["data"]["product"] == {"name": "Casque", "priceCents": 24990}


def test_creation_attribue_l_id_suivant(client):
    body = run(client, 'mutation { createProduct(input: {name: "Câble", category: "cable", priceCents: 990, '
                       'attributes: {longueur_m: 2}}) { productId status } }')
    assert body["data"]["createProduct"] == {"productId": 2, "status": "ACTIVE"}


def test_prix_negatif_refuse(client):
    body = run(client, "mutation { updateProduct(productId: 1, changes: {priceCents: -1}) { name } }")
    assert body["errors"][0]["extensions"]["code"] == "VALIDATION_ERROR"


def test_produit_inconnu(client):
    body = run(client, "mutation { archiveProduct(productId: 99) { name } }")
    assert body["errors"][0]["extensions"]["code"] == "PRODUCT_NOT_FOUND"


def test_la_recherche_par_mot_filtre_les_produits(client):
    assert run(client, '{ products(search: "casque") { productId } }')["data"]["products"] == [{"productId": 1}]
    assert run(client, '{ products(search: "enceinte") { productId } }')["data"]["products"] == []


def test_un_produit_archive_disparait_de_la_liste(client):
    run(client, "mutation { archiveProduct(productId: 1) { status } }")
    assert run(client, "{ products { productId } }")["data"]["products"] == []


def test_le_code_respecte_le_contrat():
    contract = build_schema(CONTRACT.read_text(encoding="utf-8"))
    code = build_schema(graphql.schema.as_str())
    assert find_breaking_changes(contract, code) == []
    assert find_breaking_changes(code, contract) == []


DELETE = "mutation { deleteProduct(productId: 1) }"


def run(client, query):
    return client.post("/v1/graphql", json={"query": query}).json()


def test_un_produit_jamais_commande_est_supprime(client, monkeypatch):
    monkeypatch.setattr(orders_client, "is_ordered", lambda product_id: False)
    assert run(client, DELETE)["data"] == {"deleteProduct": True}
    assert run(client, "{ product(productId: 1) { name } }")["data"] == {"product": None}


def test_un_produit_commande_n_est_pas_supprime(client, monkeypatch):
    monkeypatch.setattr(orders_client, "is_ordered", lambda product_id: True)
    assert run(client, DELETE)["errors"][0]["extensions"]["code"] == "PRODUCT_ORDERED"
    assert run(client, "{ product(productId: 1) { name } }")["data"]["product"]["name"] == "Casque"


def test_suppression_refusee_si_commandes_est_en_panne(client, monkeypatch):
    monkeypatch.setattr(settings, "orders_url", "http://127.0.0.1:9")
    assert run(client, DELETE)["errors"][0]["extensions"]["code"] == "DEPENDENCY_UNAVAILABLE"
