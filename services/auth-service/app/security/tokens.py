from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings

ALGORITHM = "HS256"
ISSUER = "market-auth"


def create_token(user_id: int, token_type: str, lifetime: timedelta, roles: list[str] | None = None) -> str: # on créer un jeton signé avec jwt secret
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "type": token_type, "iss": ISSUER, "iat": now, "exp": now + lifetime}
    if roles is not None:
        claims["roles"] = roles
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM) #ici on signe


def read_token(token: str, token_type: str) -> dict:
    claims = jwt.decode(
        token, settings.jwt_secret, algorithms=[ALGORITHM], issuer=ISSUER,
        options={"require": ["sub", "exp", "iss"]},
    )#ici on vérifie avec decode
    if claims.get("type") != token_type:
        raise jwt.InvalidTokenError("mauvais type de jeton")
    return claims
