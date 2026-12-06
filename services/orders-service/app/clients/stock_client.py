from app.core.config import settings
from app.core.resilience import DependencyUnavailable, ResilientClient

client = ResilientClient(
    "stock", settings.stock_url, timeout=settings.http_timeout_seconds,
    headers={"X-API-Key": settings.orders_api_key},
)

REFUSALS = ("INSUFFICIENT_STOCK", "STOCK_NOT_FOUND")


class StockRefused(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def reserve(order_id: int, lines: list[dict]) -> str:
    response = client.request("POST", "/v1/reservations", json={"order_id": order_id, "items": lines})
    if response.status_code in (200, 201):
        return response.json()["status"]
    code = response.json().get("code")
    if code in REFUSALS:
        raise StockRefused(code)
    raise DependencyUnavailable("stock", f"HTTP {response.status_code}")


def release(order_id: int) -> None:
    response = client.request("POST", f"/v1/reservations/{order_id}/release")
    if response.status_code == 200:
        return
    if response.status_code == 404 and response.json().get("code") == "RESERVATION_NOT_FOUND":
        return
    raise DependencyUnavailable("stock", f"HTTP {response.status_code}")
