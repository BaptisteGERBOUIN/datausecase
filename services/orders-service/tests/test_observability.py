from fastapi.testclient import TestClient

from app.main import app


def test_l_etat_des_circuits_est_expose():
    metrics = TestClient(app).get("/metrics").text
    for dependency in ("auth", "catalog", "stock", "payment"):
        assert f'circuit_breaker_state{{dependency="{dependency}"}}' in metrics
