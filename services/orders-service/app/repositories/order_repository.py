from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.order import Customer, Order, OrderItem


def get_customer(session: Session, customer_id: int) -> Customer | None:
    return session.get(Customer, customer_id)


def find_customer_by_user(session: Session, user_id: int) -> Customer | None:
    return session.scalar(select(Customer).where(Customer.user_id == user_id))


def create_customer(session: Session, user_id: int, name: str, email: str) -> Customer:
    customer = Customer(user_id=user_id, name=name, email=email)
    session.add(customer)
    session.flush()
    return customer


def customers_by_id(session: Session, customer_ids: set[int]) -> dict[int, Customer]:
    query = select(Customer).where(Customer.id.in_(customer_ids))
    return {customer.id: customer for customer in session.scalars(query)}


def items_by_order(session: Session, order_ids: list[int]) -> dict[int, list[OrderItem]]:
    query = select(OrderItem).where(OrderItem.order_id.in_(order_ids)).order_by(OrderItem.product_id)
    found: dict[int, list[OrderItem]] = {}
    for item in session.scalars(query):
        found.setdefault(item.order_id, []).append(item)
    return found


def get(session: Session, order_id: int) -> Order | None:
    return session.get(Order, order_id)


def find_by_key(session: Session, key: str) -> Order | None:
    return session.scalar(select(Order).where(Order.idempotency_key == key))


def list_recent(
    session: Session, status: str | None, limit: int, product_id: int | None = None, customer_id: int | None = None
) -> list[Order]:
    query = select(Order).order_by(Order.created_at.desc(), Order.id.desc()).limit(limit)
    if customer_id:
        query = query.where(Order.customer_id == customer_id)
    if status:
        query = query.where(Order.status == status)
    if product_id:
        query = query.where(Order.id.in_(select(OrderItem.order_id).where(OrderItem.product_id == product_id)))
    return list(session.scalars(query))


def list_to_recover(session: Session, stale_before: datetime) -> list[Order]:
    query = select(Order).where(
        or_(
            Order.status == "compensation_en_attente",
            (Order.status == "en_attente") & (Order.created_at < stale_before),
        )
    )
    return list(session.scalars(query))


def list_items(session: Session, order_id: int) -> list[OrderItem]:
    query = select(OrderItem).where(OrderItem.order_id == order_id).order_by(OrderItem.product_id)
    return list(session.scalars(query))


def create(session: Session, customer_id: int, key: str, total_cents: int, lines: list[dict]) -> Order:
    order = Order(customer_id=customer_id, idempotency_key=key, status="en_attente", total_cents=total_cents)
    session.add(order)
    session.flush()
    for line in lines:
        session.add(OrderItem(order_id=order.id, **line))
    return order


def set_status(session: Session, order: Order, status: str, failure_reason: str | None) -> None:
    order.status = status
    order.failure_reason = failure_reason
