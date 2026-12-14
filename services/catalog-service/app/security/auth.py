import hmac
import logging
from dataclasses import dataclass

import jwt
from strawberry.permission import BasePermission

from app.core.config import settings
from app.exceptions import ForbiddenError, UnauthorizedError

logger = logging.getLogger("security")


@dataclass
class Caller:
    id: str
    roles: list[str]


def identify(token: str | None, api_key: str | None) -> Caller | None:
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
    class RolePermission(BasePermission):
        def has_permission(self, source, info, **kwargs) -> bool:
            headers = info.context["request"].headers
            scheme, _, token = headers.get("authorization", "").partition(" ")
            caller = identify(token if scheme.lower() == "bearer" else None, headers.get("x-api-key"))
            authorize(caller, allowed, info.field_name)
            info.context["caller"] = caller
            return True

    return RolePermission


def authorize(caller: Caller | None, allowed: tuple, action: str) -> None:
    if caller is None:
        logger.warning("401 utilisateur inconnu : %s", action)
        raise UnauthorizedError("Jeton ou clé d'API absent, invalide ou expiré")
    if not set(caller.roles) & set(allowed):
        logger.warning("403 utilisateur %s (%s) : %s", caller.id, ",".join(caller.roles), action)
        raise ForbiddenError("Votre rôle ne permet pas cette action")
    logger.info("autorisé : utilisateur %s : %s", caller.id, action)
