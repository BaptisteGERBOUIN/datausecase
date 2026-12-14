from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.auth import LoginRequest, Profile, RefreshRequest, RegisterRequest, Tokens
from app.security.auth import Caller, require_role
from app.services import auth_service

router = APIRouter(prefix="/v1/auth", tags=["authentification"])


@router.post("/login", response_model=Tokens, summary="Se connecter")
def login(body: LoginRequest, session: Session = Depends(get_session)) -> Tokens:
    return auth_service.login(session, body.email, body.password)


@router.post("/register", response_model=Tokens, status_code=201, summary="Créer un compte client")
def register(body: RegisterRequest, session: Session = Depends(get_session)) -> Tokens:
    return auth_service.register(session, body)


@router.get("/me", response_model=Profile, summary="Lire son propre compte")
def me(
    caller: Caller = Depends(require_role("admin", "catalog_manager", "analyst", "logistics", "customer")),
    session: Session = Depends(get_session),
) -> Profile:
    return auth_service.profile(session, int(caller.id))


@router.post("/refresh", response_model=Tokens, summary="Renouveler les jetons")
def refresh(body: RefreshRequest, session: Session = Depends(get_session)) -> Tokens:
    return auth_service.refresh(session, body.refresh_token)
