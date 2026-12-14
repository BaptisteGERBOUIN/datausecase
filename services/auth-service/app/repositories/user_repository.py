from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import Role, User, UserRole


def find_by_email(session: Session, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email))


def get(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def create(session: Session, email: str, password_hash: str, name: str | None = None) -> User:
    user = User(email=email, password_hash=password_hash, is_active=True, name=name)
    session.add(user)
    session.flush()
    return user


def add_role(session: Session, user_id: int, role_name: str) -> None:
    role_id = session.scalar(select(Role.id).where(Role.name == role_name))
    if session.get(UserRole, (user_id, role_id)) is None:
        session.add(UserRole(user_id=user_id, role_id=role_id))


def list_roles(session: Session, user_id: int) -> list[str]:
    query = (
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
        .order_by(Role.name)
    )
    return list(session.scalars(query))
