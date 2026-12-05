from sqlalchemy.orm import Session

from app.exceptions import InsufficientStockError, ReservationNotFoundError, StockNotFoundError
from app.repositories import reservation_repository, stock_repository
from app.schemas.reservation import ReservationLine, ReservationOut, ReservationRequest

#to_out sert juste à fabriquer la réponse à partir de la base.
def to_out(session: Session, order_id: int, status: str) -> ReservationOut:
    items = reservation_repository.list_items(session, order_id)
    lines = [ReservationLine(product_id=item.product_id, quantity=item.quantity) for item in items]
    return ReservationOut(order_id=order_id, status=status, items=lines)


def reserve(session: Session, request: ReservationRequest) -> tuple[ReservationOut, bool]:
    existing = reservation_repository.get(session, request.order_id)
    if existing is not None:
        return to_out(session, existing.order_id, existing.status), False

    for item in request.items:
        if stock_repository.get_by_product_id(session, item.product_id) is None:
            raise StockNotFoundError(f"Aucun stock pour le produit {item.product_id}")

    reservation_repository.create(session, request.order_id, request.items)

    for item in request.items:
        if not reservation_repository.decrement(session, item.product_id, item.quantity):
            session.rollback()
            raise InsufficientStockError(f"Stock insuffisant pour le produit {item.product_id}")

    session.commit()
    return ReservationOut(order_id=request.order_id, status="reserved", items=request.items), True


def release(session: Session, order_id: int) -> ReservationOut:
    if reservation_repository.get(session, order_id) is None:
        raise ReservationNotFoundError(f"Aucune réservation pour la commande {order_id}")

    if reservation_repository.mark_released(session, order_id):
        for item in reservation_repository.list_items(session, order_id):
            reservation_repository.increment(session, item.product_id, item.quantity)
        session.commit()

    return to_out(session, order_id, "released")
