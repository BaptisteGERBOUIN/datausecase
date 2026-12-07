from fastapi.testclient import TestClient

from app.main import app
from app.security import auth


def test_les_erreurs_graphql_sont_comptees(monkeypatch):
    monkeypatch.setattr(auth, "identify", lambda *args: None)
    client = TestClient(app)
    client.post("/v1/graphql", json={"query": "{ product(productId: 1) { name } }"})
    assert 'graphql_errors_total{code="UNAUTHENTICATED"}' in client.get("/metrics").text
