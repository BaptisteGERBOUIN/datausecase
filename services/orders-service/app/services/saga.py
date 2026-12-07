import logging

from prometheus_client import Counter
from sqlalchemy.orm import Session

from app.clients import payment_client, stock_client
from app.core import events
from app.core.resilience import DependencyUnavailable
from app.models.order import Order
from app.repositories import order_repository

logger = logging.getLogger("saga")
ORDERS = Counter("orders_total", "Commandes terminées par la Saga", ["status"])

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

    events.publish("stock.events", order.id, "stock.reserved", {"order_id": order.id, "items": lines})

    try:
        payment_status = payment_client.pay(order.id, order.total_cents)
    except DependencyUnavailable:
        compensate(session, order, "PAYMENT_UNAVAILABLE")
        return

    payment = {"order_id": order.id, "customer_id": order.customer_id, "amount_cents": order.total_cents}
    if payment_status == "accepted":
        events.publish("payments.events", order.id, "payment.accepted", payment)
        finish(session, order, "payee", None)
    else:
        events.publish("payments.events", order.id, "payment.refused", payment)
        compensate(session, order, "PAYMENT_REFUSED")


def compensate(session: Session, order: Order, reason: str) -> None:
    try:
        stock_client.release(order.id)
    except DependencyUnavailable:
        finish(session, order, "compensation_en_attente", reason)
        return
    events.publish("stock.events", order.id, "stock.released", {"order_id": order.id, "reason": reason})
    finish(session, order, STATUS_AFTER_COMPENSATION[reason], reason)


def finish(session: Session, order: Order, status: str, reason: str | None) -> None:
    order_repository.set_status(session, order, status, reason)
    session.commit()
    ORDERS.labels(status).inc()
    logger.info("commande %s : %s (%s)", order.id, status, reason or "ok")
    if status == "payee":
        events.publish("orders.events", order.id, "order.paid", {"order_id": order.id, "total_cents": order.total_cents})
    else:
        events.publish(
            "orders.events",
            order.id,
            "order.cancelled",
            {"order_id": order.id, "status": status, "reason": reason, "total_cents": order.total_cents},
        )
