import logging
from datetime import timedelta

import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.exceptions import InvalidCredentialsError, InvalidTokenError
from app.models.user import User
from app.repositories import user_repository
from app.schemas.auth import Tokens
from app.security import passwords, tokens

logger = logging.getLogger("auth")


def login(session: Session, email: str, password: str) -> Tokens:
    #on cherche l'utilisateur, véridie l'empreinte et le compte actif, puis on fabrique les deux juetons
    user = user_repository.find_by_email(session, email.strip().lower())
    password_hash = user.password_hash if user else passwords.UNKNOWN_USER_HASH
    valid = passwords.verify_password(password, password_hash)
    if user is None or not valid or not user.is_active:
        logger.warning("401 connexion refusée (utilisateur %s)", user.id if user else "inconnu")
        raise InvalidCredentialsError("Email ou mot de passe incorrect")
    logger.info("connexion de l'utilisateur %s", user.id)
    return issue_tokens(session, user)


def refresh(session: Session, refresh_token: str) -> Tokens:
    try:
        claims = tokens.read_token(refresh_token, "refresh")
    except jwt.InvalidTokenError:
        logger.warning("401 jeton de renouvellement refusé")
        raise InvalidTokenError("Jeton de renouvellement invalide ou expiré")
    user = user_repository.get(session, int(claims["sub"]))
    if user is None or not user.is_active:
        logger.warning("401 renouvellement refusé (utilisateur %s)", claims["sub"])
        raise InvalidTokenError("Ce compte n'est plus actif")
    return issue_tokens(session, user)


def issue_tokens(session: Session, user: User) -> Tokens:
    lifetime = timedelta(minutes=settings.jwt_expire_minutes)
    roles = user_repository.list_roles(session, user.id)
    return Tokens(
        access_token=tokens.create_token(user.id, "access", lifetime, roles),
        refresh_token=tokens.create_token(user.id, "refresh", timedelta(days=settings.refresh_expire_days)),
        expires_in=int(lifetime.total_seconds()),
    )
