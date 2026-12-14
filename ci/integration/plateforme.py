import os
import subprocess
import time
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
GATEWAY = os.environ.get("GATEWAY_URL", "http://localhost:8000")


def setting(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name]
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{name}="):
            return line.split("=", 1)[1].strip().strip('"')
    raise RuntimeError(f"{name} absent de .env")


def call(method: str, path: str, headers: dict | None = None, **kwargs) -> requests.Response:
    for _ in range(4):
        response = requests.request(method, GATEWAY + path, headers=headers, timeout=15, **kwargs)
        if response.status_code != 429 or path == "/v1/auth/register":
            return response
        time.sleep(int(response.headers.get("Retry-After", 20)) + 1)
    return response


def bearer(tokens: requests.Response) -> dict:
    return {"Authorization": "Bearer " + tokens.json()["access_token"]}


def login(email: str) -> dict:
    response = call("POST", "/v1/auth/login", json={"email": email, "password": setting("DEMO_USERS_PASSWORD")})
    assert response.status_code == 200, response.text
    return bearer(response)


def register() -> dict:
    email = f"test-{uuid.uuid4().hex[:10]}@example.com"
    body = {"name": "Client de test", "email": email, "password": uuid.uuid4().hex}
    response = call("POST", "/v1/auth/register", json=body)
    if response.status_code == 429:
        time.sleep(61)
        response = call("POST", "/v1/auth/register", json=body)
    assert response.status_code == 201, response.text
    return bearer(response)


def order(headers: dict, product_id: int, quantity: int = 1, key: str | None = None) -> requests.Response:
    body = {"items": [{"product_id": product_id, "quantity": quantity}]}
    return call("POST", "/v1/orders", {**headers, "Idempotency-Key": key or str(uuid.uuid4())}, json=body)


def products() -> list[dict]:
    query = "{ products { productId name priceCents } }"
    return call("POST", "/v1/public/graphql", json={"query": query}).json()["data"]["products"]


def stock(headers: dict, product_id: int) -> dict:
    response = call("GET", f"/v1/inventory/{product_id}", headers)
    assert response.status_code == 200, response.text
    return response.json()


def set_stock(headers: dict, item: dict, quantity: int) -> None:
    body = {"warehouse_id": item["warehouse_id"], "quantity": quantity}
    response = call("PUT", f"/v1/inventory/{item['product_id']}", headers, json=body)
    assert response.status_code == 200, response.text


def wait_until(check, limit: float, pause: float = 2.0) -> float:
    started = time.monotonic()
    while time.monotonic() - started < limit:
        if check():
            return time.monotonic() - started
        time.sleep(pause)
    raise AssertionError(f"rien après {limit:g} s")


def alert_for(headers: dict, order_id: int) -> bool:
    alerts = call("GET", "/v1/dashboard/summary", headers).json()["alerts"]
    return any(alert["entity"] == f"order:{order_id}" for alert in alerts)


def compose(*arguments: str) -> str:
    result = subprocess.run(["docker", "compose", *arguments], cwd=ROOT, capture_output=True, text=True, check=True)
    return result.stdout
