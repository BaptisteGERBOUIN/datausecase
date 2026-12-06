from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import UserAlreadyExistsError, UserNotFoundError
from app.models.user import User
from app.repositories import user_repository
from app.schemas.admin import RoleAssignment, UserCreate, UserOut
from app.security import passwords


def create_user(session: Session, request: UserCreate) -> UserOut:
    email = request.email.strip().lower()
    if user_repository.find_by_email(session, email):
        raise UserAlreadyExistsError("Un compte existe déjà avec cet email")
    try:
        user = user_repository.create(session, email, passwords.hash_password(request.password))
        for role in request.roles:
            user_repository.add_role(session, user.id, role)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise UserAlreadyExistsError("Un compte existe déjà avec cet email")
    return to_out(session, user)


def assign_role(session: Session, request: RoleAssignment) -> UserOut:
    user = user_repository.get(session, request.user_id)
    if user is None:
        raise UserNotFoundError(f"Utilisateur {request.user_id} introuvable")
    user_repository.add_role(session, user.id, request.role)
    session.commit()
    return to_out(session, user)


def to_out(session: Session, user: User) -> UserOut:
    roles = user_repository.list_roles(session, user.id)
    return UserOut(id=user.id, email=user.email, is_active=user.is_active, roles=roles)
