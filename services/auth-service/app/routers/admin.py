from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.admin import RoleAssignment, UserCreate, UserOut
from app.security.auth import require_role
from app.services import admin_service

router = APIRouter(prefix="/v1/admin", tags=["administration"], dependencies=[Depends(require_role("admin"))])


@router.post("/users", response_model=UserOut, status_code=201, summary="Créer un utilisateur")
def create_user(body: UserCreate, session: Session = Depends(get_session)) -> UserOut:
    return admin_service.create_user(session, body)


@router.post("/roles", response_model=UserOut, summary="Attribuer un rôle à un utilisateur")
def assign_role(body: RoleAssignment, session: Session = Depends(get_session)) -> UserOut:
    return admin_service.assign_role(session, body)
