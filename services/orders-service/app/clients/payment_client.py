from app.core.config import settings
from app.core.resilience import DependencyUnavailable, ResilientClient

client = ResilientClient(
    "payment", settings.payment_url, timeout=settings.http_timeout_seconds,
    headers={"X-API-Key": settings.orders_api_key},
)


def pay(order_id: int, amount_cents: int) -> str:
    response = client.request("POST", "/v1/payments", json={"order_id": order_id, "amount_cents": amount_cents})
    if response.status_code in (200, 201):
        return response.json()["status"]
    raise DependencyUnavailable("payment", f"HTTP {response.status_code}")
