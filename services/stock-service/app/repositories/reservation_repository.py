from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.inventory import Reservation, ReservationItem, Stock


def get(session: Session, order_id: int) -> Reservation | None:
    return session.get(Reservation, order_id)


def list_items(session: Session, order_id: int) -> list[ReservationItem]:
    query = select(ReservationItem).where(ReservationItem.order_id == order_id).order_by(ReservationItem.product_id)
    return list(session.scalars(query))


def decrement(session: Session, product_id: int, quantity: int) -> bool:
    query = (
        update(Stock)
        .where(Stock.product_id == product_id, Stock.quantity >= quantity)
        .values(quantity=Stock.quantity - quantity)
    )
    result = session.execute(query)
    return result.rowcount == 1 #ici rowcount c'est le nombre de lignes modifiees


def increment(session: Session, product_id: int, quantity: int) -> None:
    query = update(Stock).where(Stock.product_id == product_id).values(quantity=Stock.quantity + quantity)
    session.execute(query)


def create(session: Session, order_id: int, items: list) -> None:
    session.add(Reservation(order_id=order_id, status="reserved"))
    session.flush() # on envoie l'écriture à la base sans la valider
    for item in items:
        session.add(ReservationItem(order_id=order_id, product_id=item.product_id, quantity=item.quantity))


def mark_released(session: Session, order_id: int) -> bool:
    query = (
        update(Reservation)
        .where(Reservation.order_id == order_id, Reservation.status == "reserved")
        .values(status="released")
    )
    result = session.execute(query)
    return result.rowcount == 1
