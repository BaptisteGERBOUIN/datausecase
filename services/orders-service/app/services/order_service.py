from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clients import catalog_client
from app.core import events
from app.core.resilience import DependencyUnavailable
from app.exceptions import (
    CustomerNotFoundError,
    IdempotencyConflictError,
    InvalidTransitionError,
    OrderNotFoundError,
    ProductNotFoundError,
    ProductUnavailableError,
)
from app.models.order import Order
from app.repositories import order_repository
from app.schemas.order import OrderLine, OrderOut, OrderRequest
from app.services import saga


def create_order(session: Session, key: str, request: OrderRequest) -> tuple[OrderOut, bool]:
    existing = order_repository.find_by_key(session, key)
    if existing:
        return replay(session, existing, request), False

    if order_repository.get_customer(session, request.customer_id) is None:
        raise CustomerNotFoundError(f"Client {request.customer_id} inconnu")

    lines = price_lines(request)
    total = sum(line["quantity"] * line["unit_price_cents"] for line in lines)

    try:
        order = order_repository.create(session, request.customer_id, key, total, lines)
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = order_repository.find_by_key(session, key)
        if existing is None:
            raise
        return replay(session, existing, request), False

    events.publish(
        "orders.events",
        order.id,
        "order.created",
        {"order_id": order.id, "customer_id": order.customer_id, "total_cents": total, "items": lines},
    )
    saga.run(session, order)
    return to_out(session, order), True


def price_lines(request: OrderRequest) -> list[dict]:
    lines = []
    for item in request.items:
        product = catalog_client.get_product(item.product_id)
        if product is None:
            raise ProductNotFoundError(f"Produit {item.product_id} inconnu")
        if product["status"] != "ACTIVE":
            raise ProductUnavailableError(f"Produit {item.product_id} archivé")
        lines.append(
            {"product_id": item.product_id, "quantity": item.quantity, "unit_price_cents": product["priceCents"]}
        )
    return lines


def replay(session: Session, order: Order, request: OrderRequest) -> OrderOut:
    saved = {(item.product_id, item.quantity) for item in order_repository.list_items(session, order.id)}
    asked = {(item.product_id, item.quantity) for item in request.items}
    if order.customer_id != request.customer_id or saved != asked:
        raise IdempotencyConflictError("Cette clé a déjà servi pour une autre commande")
    return to_out(session, order)


def list_orders(session: Session, status: str | None, limit: int, product_id: int | None = None) -> list[OrderOut]:
    return [to_out(session, order) for order in order_repository.list_recent(session, status, limit, product_id)]


PREVIOUS_STATUS = {"en_preparation": "payee", "livree": "en_preparation"}


def change_status(session: Session, order_id: int, status: str) -> OrderOut:
    order = order_repository.get(session, order_id)
    if order is None:
        raise OrderNotFoundError(f"Commande {order_id} introuvable")
    if order.status != status:
        if order.status != PREVIOUS_STATUS[status]:
            raise InvalidTransitionError(f"Une commande {order.status} ne peut pas passer à {status}")
        order.status = status
        session.commit()
    return to_out(session, order)


def get_order(session: Session, order_id: int) -> OrderOut:
    order = order_repository.get(session, order_id)
    if order is None:
        raise OrderNotFoundError(f"Commande {order_id} introuvable")
    result = to_out(session, order)
    try:
        for line in result.items:
            product = catalog_client.get_product(line.product_id)
            line.product_name = product["name"] if product else None
    except DependencyUnavailable:
        pass
    return result


def to_out(session: Session, order: Order) -> OrderOut:
    customer = order_repository.get_customer(session, order.customer_id)
    items = [
        OrderLine(product_id=item.product_id, quantity=item.quantity, unit_price_cents=item.unit_price_cents)
        for item in order_repository.list_items(session, order.id)
    ]
    return OrderOut(
        id=order.id,
        reference=f"CMD-{order.id:06d}",
        customer_id=order.customer_id,
        customer_name=customer.name,
        status=order.status,
        failure_reason=order.failure_reason,
        total_cents=order.total_cents,
        created_at=order.created_at,
        items=items,
    )
