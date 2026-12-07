import json
import logging

from fastapi.testclient import TestClient

from app.core.observability import JsonFormatter
from app.main import app
from app.security import auth


def test_les_refus_sont_comptes_par_route(monkeypatch):
    monkeypatch.setattr(auth, "identify", lambda *args: None)
    client = TestClient(app)
    client.get("/v1/inventory/1")
    client.get("/health")
    metrics = client.get("/metrics").text
    assert 'route="/v1/inventory/{product_id}",service="stock-service",status="401"' in metrics
    assert 'route="/health"' not in metrics


def test_les_logs_sont_en_json():
    record = logging.LogRecord("security", logging.WARNING, "f", 1, "403 utilisateur %s", ("3",), None)
    entry = json.loads(JsonFormatter("stock-service").format(record))
    assert (entry["service"], entry["level"], entry["message"]) == ("stock-service", "WARNING", "403 utilisateur 3")
