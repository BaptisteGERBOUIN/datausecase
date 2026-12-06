from app.core.config import settings
from app.core.resilience import DependencyUnavailable, ResilientClient

client = ResilientClient(
    "catalog", settings.catalog_url, timeout=settings.http_timeout_seconds,
    headers={"X-API-Key": settings.orders_api_key},
)

QUERY = """
query Product($id: Int!) {
  product(productId: $id) { productId name priceCents status }
}
"""


def get_product(product_id: int) -> dict | None:
    response = client.request("POST", "/v1/graphql", json={"query": QUERY, "variables": {"id": product_id}})
    if response.status_code != 200:
        raise DependencyUnavailable("catalog", f"HTTP {response.status_code}")
    body = response.json()
    if body.get("errors"):
        code = body["errors"][0].get("extensions", {}).get("code")
        if code == "PRODUCT_NOT_FOUND":
            return None
        raise DependencyUnavailable("catalog", code or "GRAPHQL_ERROR")
    return body["data"]["product"]
