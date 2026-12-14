from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clients import auth_client, catalog_client
from app.core import events
from app.core.resilience import DependencyUnavailable
from app.exceptions import (
    CustomerNotFoundError,
    CustomerRequiredError,
    ForbiddenError,
    IdempotencyConflictError,
    InvalidTransitionError,
    OrderNotFoundError,
    ProductNotFoundError,
    ProductUnavailableError,
)
from app.models.order import Customer, Order
from app.repositories import order_repository
from app.schemas.order import OrderLine, OrderOut, OrderRequest
from app.security.auth import Caller
from app.services import saga


ORDER_FOR_ANYONE = {"admin", "service_account"}
READ_ANY_ORDER = {"admin", "analyst", "logistics", "service_account"}


def own_customer(session: Session, caller: Caller) -> Customer:
    user_id = int(caller.id)
    customer = order_repository.find_customer_by_user(session, user_id)
    if customer:
        return customer
    profile = auth_client.get_profile(caller.token)
    try:
        customer = order_repository.create_customer(
            session, user_id, profile["name"] or profile["email"], profile["email"]
        )
        session.commit()
    except IntegrityError:
        session.rollback()
        customer = order_repository.find_customer_by_user(session, user_id)
        if customer is None:
            raise
    return customer


def customer_for(session: Session, caller: Caller, requested: int | None) -> int:
    if ORDER_FOR_ANYONE & set(caller.roles):
        if requested is None:
            raise CustomerRequiredError("customer_id est obligatoire")
        return requested
    own = own_customer(session, caller).id
    if requested not in (None, own):
        raise ForbiddenError("Vous ne pouvez commander que pour vous-même")
    return own


def create_order(
    session: Session, key: str, request: OrderRequest, caller: Caller, session_id: str | None = None
) -> tuple[OrderOut, bool]:
    customer_id = customer_for(session, caller, request.customer_id)
    existing = order_repository.find_by_key(session, key)
    if existing:
        return replay(session, existing, customer_id, request), False

    if order_repository.get_customer(session, customer_id) is None:
        raise CustomerNotFoundError(f"Client {customer_id} inconnu")

    lines = price_lines(request)
    total = sum(line["quantity"] * line["unit_price_cents"] for line in lines)

    try:
        order = order_repository.create(session, customer_id, key, total, lines)
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = order_repository.find_by_key(session, key)
        if existing is None:
            raise
        return replay(session, existing, customer_id, request), False

    created = {"order_id": order.id, "customer_id": order.customer_id, "total_cents": total, "items": lines}
    if session_id:
        created["session_id"] = session_id
    events.publish("orders.events", order.id, "order.created", created)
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


def replay(session: Session, order: Order, customer_id: int, request: OrderRequest) -> OrderOut:
    saved = {(item.product_id, item.quantity) for item in order_repository.list_items(session, order.id)}
    asked = {(item.product_id, item.quantity) for item in request.items}
    if order.customer_id != customer_id or saved != asked:
        raise IdempotencyConflictError("Cette clé a déjà servi pour une autre commande")
    return to_out(session, order)


def list_orders(
    session: Session, caller: Caller, status: str | None, limit: int, product_id: int | None = None
) -> list[OrderOut]:
    customer_id = None
    if not READ_ANY_ORDER & set(caller.roles):
        customer = order_repository.find_customer_by_user(session, int(caller.id))
        if customer is None:
            return []
        customer_id = customer.id
    orders = order_repository.list_recent(session, status, limit, product_id, customer_id)
    return to_out_many(session, orders)


def can_read(session: Session, caller: Caller, order: Order) -> bool:
    if READ_ANY_ORDER & set(caller.roles):
        return True
    customer = order_repository.find_customer_by_user(session, int(caller.id))
    return customer is not None and order.customer_id == customer.id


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


def get_order(session: Session, order_id: int, caller: Caller) -> OrderOut:
    order = order_repository.get(session, order_id)
    if order is None or not can_read(session, caller, order):
        raise OrderNotFoundError(f"Commande {order_id} introuvable")
    result = to_out(session, order)
    try:
        for line in result.items:
            product = catalog_client.get_product(line.product_id)
            line.product_name = product["name"] if product else None
    except DependencyUnavailable:
        pass
    return result


def to_out_many(session: Session, orders: list[Order]) -> list[OrderOut]:
    if not orders:
        return []
    customers = order_repository.customers_by_id(session, {order.customer_id for order in orders})
    items = order_repository.items_by_order(session, [order.id for order in orders])
    return [build_out(order, customers[order.customer_id], items.get(order.id, [])) for order in orders]


def to_out(session: Session, order: Order) -> OrderOut:
    customer = order_repository.get_customer(session, order.customer_id)
    return build_out(order, customer, order_repository.list_items(session, order.id))


def build_out(order: Order, customer: Customer, items: list) -> OrderOut:
    lines = [
        OrderLine(product_id=item.product_id, quantity=item.quantity, unit_price_cents=item.unit_price_cents)
        for item in items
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
        items=lines,
    )
