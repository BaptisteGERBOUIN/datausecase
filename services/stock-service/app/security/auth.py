import hmac
import logging
from dataclasses import dataclass

import jwt
from fastapi import Depends, Request
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.exceptions import ForbiddenError, UnauthorizedError

logger = logging.getLogger("security")


@dataclass
class Caller:
    id: str
    roles: list[str]


bearer = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def identify(token: str | None, api_key: str | None) -> Caller | None:
    # cette fonction répond à "qui es tu"
    if api_key:
        if settings.orders_api_key and hmac.compare_digest(api_key.encode(), settings.orders_api_key.encode()):
            return Caller("orders-service", ["service_account"])
        return None
    if not token or not settings.jwt_secret:
        return None
    try:
        claims = jwt.decode(
            token, settings.jwt_secret, algorithms=["HS256"], issuer="market-auth",
            options={"require": ["sub", "exp", "iss"]},
        )
    except jwt.InvalidTokenError:
        return None
    if claims.get("type") != "access":
        return None
    return Caller(claims["sub"], claims.get("roles", []))


def require_role(*allowed: str):
    def check(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
        api_key: str | None = Depends(api_key_header),
    ) -> Caller:
        caller = identify(credentials.credentials if credentials else None, api_key)
        authorize(caller, allowed, f"{request.method} {request.url.path}")
        return caller

    return check


def authorize(caller: Caller | None, allowed: tuple, action: str) -> None:
    #ton role est il authorised? Quand on reçoit un appel, on controle le droit ici
    if caller is None:
        logger.warning("401 utilisateur inconnu : %s", action)
        raise UnauthorizedError("Jeton ou clé d'API absent, invalide ou expiré")
    if not set(caller.roles) & set(allowed):
        logger.warning("403 utilisateur %s (%s) : %s", caller.id, ",".join(caller.roles), action)
        raise ForbiddenError("Votre rôle ne permet pas cette action")
    logger.info("autorisé : utilisateur %s : %s", caller.id, action)
