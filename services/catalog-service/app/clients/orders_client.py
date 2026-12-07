import httpx

from app.core.config import settings
from app.exceptions import DependencyError


def is_ordered(product_id: int) -> bool:
    try:
        response = httpx.get(
            f"{settings.orders_url}/v1/orders",
            params={"product_id": product_id, "limit": 1},
            headers={"X-API-Key": settings.catalog_api_key},
            timeout=settings.http_timeout_seconds,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        raise DependencyError("Service Commandes indisponible : suppression refusée")
    return bool(response.json())
