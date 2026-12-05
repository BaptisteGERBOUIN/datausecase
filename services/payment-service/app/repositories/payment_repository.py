from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.payment import Payment


def get_by_order_id(session: Session, order_id: int) -> Payment | None:
    return session.scalar(select(Payment).where(Payment.order_id == order_id))


def add(session: Session, order_id: int, amount_cents: int, status: str) -> None:
    session.add(Payment(order_id=order_id, amount_cents=amount_cents, status=status))
