import httpx

from app.core.config import settings

PRODUCTS_QUERY = "{ products { productId name } }"


class UpstreamError(Exception):
    pass


def request(method: str, url: str, **kwargs):
    try:
        response = httpx.request(method, url, timeout=settings.http_timeout_seconds, **kwargs)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise UpstreamError(str(error))


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def inventory(token: str) -> list[dict]:
    return request("GET", f"{settings.stock_url}/v1/inventory", headers=bearer(token))


def warehouses(token: str) -> list[dict]:
    return request("GET", f"{settings.stock_url}/v1/warehouses", headers=bearer(token))


def product_names(token: str) -> dict[int, str]:
    body = request("POST", f"{settings.catalog_url}/v1/graphql", json={"query": PRODUCTS_QUERY}, headers=bearer(token))
    if body.get("errors"):
        raise UpstreamError(body["errors"][0]["message"])
    return {product["productId"]: product["name"] for product in body["data"]["products"]}


def prometheus(expression: str) -> list[dict]:
    body = request("GET", f"{settings.prometheus_url}/api/v1/query", params={"query": expression})
    return body["data"]["result"]
