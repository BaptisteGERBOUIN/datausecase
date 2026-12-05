import logging

from sqlalchemy.orm import Session

from app.clients import payment_client, stock_client
from app.core.resilience import DependencyUnavailable
from app.models.order import Order
from app.repositories import order_repository

logger = logging.getLogger("saga")

STATUS_AFTER_COMPENSATION = {
    "PAYMENT_REFUSED": "paiement_echec",
    "PAYMENT_UNAVAILABLE": "paiement_echec",
    "STOCK_UNAVAILABLE": "annulee",
}


def run(session: Session, order: Order) -> None:
    lines = [
        {"product_id": item.product_id, "quantity": item.quantity}
        for item in order_repository.list_items(session, order.id)
    ]

    try:
        reservation_status = stock_client.reserve(order.id, lines)
    except stock_client.StockRefused as refusal:
        finish(session, order, "annulee", refusal.code)
        return
    except DependencyUnavailable:
        compensate(session, order, "STOCK_UNAVAILABLE")
        return

    if reservation_status != "reserved":
        finish(session, order, "annulee", "RESERVATION_ALREADY_RELEASED")
        return

    try:
        payment_status = payment_client.pay(order.id, order.total_cents)
    except DependencyUnavailable:
        compensate(session, order, "PAYMENT_UNAVAILABLE")
        return

    if payment_status == "accepted":
        finish(session, order, "payee", None)
    else:
        compensate(session, order, "PAYMENT_REFUSED")


def compensate(session: Session, order: Order, reason: str) -> None:
    try:
        stock_client.release(order.id)
    except DependencyUnavailable:
        finish(session, order, "compensation_en_attente", reason)
        return
    finish(session, order, STATUS_AFTER_COMPENSATION[reason], reason)


def finish(session: Session, order: Order, status: str, reason: str | None) -> None:
    order_repository.set_status(session, order, status, reason)
    session.commit()
    logger.info("commande %s : %s (%s)", order.id, status, reason or "ok")
