from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.exceptions import PaymentConflictError, PaymentNotFoundError
from app.repositories import payment_repository
from app.schemas.payment import PaymentOut, PaymentRequest


def to_out(payment) -> PaymentOut:
    return PaymentOut(order_id=payment.order_id, amount_cents=payment.amount_cents, status=payment.status)


def replay(payment, request: PaymentRequest) -> PaymentOut:
    if payment.amount_cents != request.amount_cents:
        raise PaymentConflictError(f"La commande {request.order_id} a déjà un paiement d'un autre montant")
    return to_out(payment)


def pay(session: Session, request: PaymentRequest) -> tuple[PaymentOut, bool]:
    existing = payment_repository.get_by_order_id(session, request.order_id)
    if existing is not None:
        return replay(existing, request), False

    status = "refused" if request.amount_cents > settings.payment_limit_cents else "accepted"
    payment_repository.add(session, request.order_id, request.amount_cents, status)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return replay(payment_repository.get_by_order_id(session, request.order_id), request), False

    return PaymentOut(order_id=request.order_id, amount_cents=request.amount_cents, status=status), True


def get_payment(session: Session, order_id: int) -> PaymentOut:
    payment = payment_repository.get_by_order_id(session, order_id)
    if payment is None:
        raise PaymentNotFoundError(f"Aucun paiement pour la commande {order_id}")
    return to_out(payment)
