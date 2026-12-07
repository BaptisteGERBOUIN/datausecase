import logging
from dataclasses import dataclass

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.exceptions import ForbiddenError, UnauthorizedError

logger = logging.getLogger("security")


@dataclass
class Caller:
    id: str
    roles: list[str]
    token: str = ""


bearer = HTTPBearer(auto_error=False)


def identify(token: str | None) -> Caller | None:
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
    return Caller(claims["sub"], claims.get("roles", []), token)


def require_role(*allowed: str):
    def check(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Caller:
        caller = identify(credentials.credentials if credentials else None)
        authorize(caller, allowed, f"{request.method} {request.url.path}")
        return caller

    return check


def authorize(caller: Caller | None, allowed: tuple, action: str) -> None:
    if caller is None:
        logger.warning("401 utilisateur inconnu : %s", action)
        raise UnauthorizedError("Jeton absent, invalide ou expiré")
    if not set(caller.roles) & set(allowed):
        logger.warning("403 utilisateur %s (%s) : %s", caller.id, ",".join(caller.roles), action)
        raise ForbiddenError("Votre rôle ne permet pas cette action")
    logger.info("autorisé : utilisateur %s : %s", caller.id, action)
