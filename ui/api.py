import base64
import json
import os
import secrets
import time
import uuid

import requests

GATEWAY = os.environ.get("GATEWAY_URL", "http://localhost:8000")
TIMEOUT = 10
SESSIONS = {}
CATALOG = {"at": 0.0, "products": []}
CATALOG_TTL = 15
PUBLIC_PRODUCTS = "{ products { productId name category priceCents attributes } }"


class ApiError(Exception):
    pass


class SessionExpired(ApiError):
    def __init__(self):
        super().__init__("Session expirée : déconnectez-vous puis reconnectez-vous.")


def send(method, path, **kwargs):
    try:
        return requests.request(method, GATEWAY + path, timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError("La gateway ne répond pas.")


def read(response):
    if response.status_code == 429:
        raise ApiError("Trop de requêtes : la gateway limite le débit. Réessayez dans une minute.")
    try:
        body = response.json()
    except ValueError:
        raise ApiError(f"Réponse illisible ({response.status_code}).")
    if response.status_code >= 400:
        message = body.get("message") or body.get("detail") or "erreur"
        raise ApiError(f"{response.status_code} : {message}")
    return body


def roles_of(token):
    payload = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))).get("roles", [])


def open_session(email, tokens):
    sid = secrets.token_urlsafe(32)
    SESSIONS[sid] = {
        "email": email,
        "access": tokens["access_token"],
        "refresh": tokens["refresh_token"],
        "roles": roles_of(tokens["access_token"]),
    }
    return sid


def login(email, password):
    return open_session(email, read(send("POST", "/v1/auth/login", json={"email": email, "password": password})))


def register(name, email, password):
    body = {"name": name, "email": email, "password": password}
    return open_session(email, read(send("POST", "/v1/auth/register", json=body)))


def public_catalog():
    if time.monotonic() - CATALOG["at"] > CATALOG_TTL or not CATALOG["products"]:
        body = read(send("POST", "/v1/public/graphql", json={"query": PUBLIC_PRODUCTS}))
        if body.get("errors"):
            raise ApiError(body["errors"][0]["message"])
        CATALOG.update(at=time.monotonic(), products=body["data"]["products"])
    return CATALOG["products"]


def track(event):
    try:
        send("POST", "/v1/shop/events", json=event)
    except ApiError:
        pass


def order_cart(sid, items, key, visitor):
    return call(
        sid, "POST", "/v1/orders",
        headers={"Idempotency-Key": key, "X-Session-Id": visitor},
        json={"items": items},
    )


def logout(sid):
    SESSIONS.pop(sid, None)


def session(sid):
    return SESSIONS.get(sid) if sid else None


def refresh(current):
    response = send("POST", "/v1/auth/refresh", json={"refresh_token": current["refresh"]})
    if response.status_code != 200:
        raise SessionExpired()
    tokens = response.json()
    current["access"] = tokens["access_token"]
    current["refresh"] = tokens["refresh_token"]


def call(sid, method, path, headers=None, **kwargs):
    current = session(sid)
    if current is None:
        raise SessionExpired()

    def attempt():
        authorization = {"Authorization": f"Bearer {current['access']}"}
        return send(method, path, headers={**authorization, **(headers or {})}, **kwargs)

    response = attempt()
    if response.status_code == 401:
        refresh(current)
        response = attempt()
    return read(response)


def graphql(sid, query, variables=None):
    body = call(sid, "POST", "/v1/graphql", json={"query": query, "variables": variables or {}})
    if body.get("errors"):
        raise ApiError(body["errors"][0]["message"])
    return body["data"]


def create_order(sid, customer_id, product_id, quantity):
    return call(
        sid, "POST", "/v1/orders",
        headers={"Idempotency-Key": str(uuid.uuid4())},
        json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": quantity}]},
    )
