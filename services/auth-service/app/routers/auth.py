from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.auth import LoginRequest, RefreshRequest, Tokens
from app.services import auth_service

router = APIRouter(prefix="/v1/auth", tags=["authentification"])


@router.post("/login", response_model=Tokens, summary="Se connecter")
def login(body: LoginRequest, session: Session = Depends(get_session)) -> Tokens:
    return auth_service.login(session, body.email, body.password)


@router.post("/refresh", response_model=Tokens, summary="Renouveler les jetons")
def refresh(body: RefreshRequest, session: Session = Depends(get_session)) -> Tokens:
    return auth_service.refresh(session, body.refresh_token)
