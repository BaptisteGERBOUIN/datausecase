from app.core.config import settings
from app.core.resilience import DependencyUnavailable, ResilientClient
from app.exceptions import UnauthorizedError

client = ResilientClient("auth", settings.auth_url, timeout=settings.http_timeout_seconds)


def get_profile(token: str) -> dict:
    response = client.request("GET", "/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    if response.status_code == 401:
        raise UnauthorizedError("Ce compte n'est plus actif")
    if response.status_code != 200:
        raise DependencyUnavailable("auth", f"HTTP {response.status_code}")
    return response.json()
