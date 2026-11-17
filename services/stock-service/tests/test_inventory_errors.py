"""Format des erreurs de GET /v1/inventory/{product_id} (sans base de données).

On remplace la vraie session par None et le repository par une fausse fonction :
le test vérifie le router + le service + le gestionnaire d'erreurs, pas PostgreSQL.
"""
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.database import get_session
from app.main import app
from app.repositories import stock_repository

FAKE_STOCK = {2: SimpleNamespace(product_id=2, warehouse_id=2, quantity=3)}


def fake_get_by_product_id(session, product_id):
    return FAKE_STOCK.get(product_id)


def make_client(monkeypatch) -> TestClient:
    app.dependency_overrides[get_session] = lambda: None
    monkeypatch.setattr(stock_repository, "get_by_product_id", fake_get_by_product_id)
    return TestClient(app)


def test_produit_existant_renvoie_200(monkeypatch):
    response = make_client(monkeypatch).get("/v1/inventory/2")
    assert response.status_code == 200
    assert response.json() == {"product_id": 2, "warehouse_id": 2, "quantity": 3}


def test_produit_inconnu_renvoie_404_au_format_du_contrat(monkeypatch):
    response = make_client(monkeypatch).get("/v1/inventory/999")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "STOCK_NOT_FOUND"
    assert "999" in body["message"]


def test_id_non_numerique_renvoie_422_au_format_du_contrat(monkeypatch):
    response = make_client(monkeypatch).get("/v1/inventory/abc")
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_id_zero_refuse_par_le_contrat(monkeypatch):
    # contrat : product_id minimum 1
    response = make_client(monkeypatch).get("/v1/inventory/0")
    assert response.status_code == 422
