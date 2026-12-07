import random
import uuid
from datetime import datetime, timedelta, timezone

CAPACITY = {1: 100, 2: 200}
PRODUCT_IDS = list(range(1, 21))
DEFAULT_STOCK = {
    product_id: (1, 20) if product_id in (1, 3, 4, 5) else (2, 8) for product_id in PRODUCT_IDS
}
FIRST_ORDER_ID = 1_000_000


def iso(moment):
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def make_event(topic, key, event_type, payload):
    event = {
        "event_id": str(uuid.uuid4()),
        "type": event_type,
        "occurred_at": iso(datetime.now(timezone.utc)),
        "payload": {**payload, "source": "generator"},
    }
    return topic, str(key), event


class Shop:
    def __init__(self, refusal_rate, receipt_rate, seed=None, late_rate=0.0, late_minutes=10, initial_stock=None, bad_rate=0.0, abandon_rate=0.0):
        self.random = random.Random(seed)
        self.refusal_rate = refusal_rate
        self.receipt_rate = receipt_rate
        self.late_rate = late_rate
        self.late_minutes = late_minutes
        self.bad_rate = bad_rate
        self.abandon_rate = abandon_rate
        initial_stock = initial_stock or DEFAULT_STOCK
        self.warehouse = {product_id: warehouse_id for product_id, (warehouse_id, quantity) in initial_stock.items()}
        self.next_order_id = FIRST_ORDER_ID
        self.prices = {product_id: self.random.randrange(500, 30000, 10) for product_id in PRODUCT_IDS}
        self.stock = {product_id: quantity for product_id, (warehouse_id, quantity) in initial_stock.items()}
        self.occupied = {
            warehouse_id: sum(quantity for product_id, quantity in self.stock.items() if self.warehouse[product_id] == warehouse_id)
            for warehouse_id in CAPACITY
        }

    def abandoned_cart(self):
        session_id = f"s-{self.random.randrange(10**6):06d}"
        product_id = self.random.choice(PRODUCT_IDS)
        return [
            make_event("clickstream", session_id, "page_view", {"session_id": session_id, "page": "product", "product_id": product_id}),
            make_event("clickstream", session_id, "add_to_cart", {"session_id": session_id, "product_id": product_id, "quantity": self.random.randint(1, 3)}),
        ]

    def new_order(self):
        if self.abandon_rate and self.random.random() < self.abandon_rate:
            return self.abandoned_cart()
        order_id = self.next_order_id
        self.next_order_id += 1
        session_id = f"s-{self.random.randrange(10**6):06d}"
        customer_id = self.random.randint(1, 5)
        products = self.random.sample(PRODUCT_IDS, self.random.randint(1, 3))
        lines = [{"product_id": product_id, "quantity": self.random.randint(1, 3)} for product_id in products]
        priced = [{**line, "unit_price_cents": self.prices[line["product_id"]]} for line in lines]
        total = sum(line["quantity"] * line["unit_price_cents"] for line in priced)

        result = [
            make_event("clickstream", session_id, "page_view", {"session_id": session_id, "page": "home", "product_id": None}),
            make_event("clickstream", session_id, "page_view", {"session_id": session_id, "page": "product", "product_id": products[0]}),
            make_event("clickstream", session_id, "add_to_cart", {"session_id": session_id, **lines[0]}),
            make_event("orders.events", order_id, "order.created", {"order_id": order_id, "customer_id": customer_id, "total_cents": total, "items": priced, "session_id": session_id}),
            make_event("stock.events", order_id, "stock.reserved", {"order_id": order_id, "items": lines}),
        ]

        payment = {"order_id": order_id, "customer_id": customer_id, "amount_cents": total}
        if self.random.random() < self.refusal_rate:
            result += [
                make_event("payments.events", order_id, "payment.refused", payment),
                make_event("stock.events", order_id, "stock.released", {"order_id": order_id, "reason": "PAYMENT_REFUSED"}),
                make_event(
                    "orders.events", order_id, "order.cancelled",
                    {"order_id": order_id, "status": "paiement_echec", "reason": "PAYMENT_REFUSED", "total_cents": total},
                ),
            ]
        else:
            result += [
                make_event("payments.events", order_id, "payment.accepted", payment),
                make_event("orders.events", order_id, "order.paid", {"order_id": order_id, "total_cents": total}),
            ]
            for line in lines:
                result += self.move(line["product_id"], line["quantity"], "out")
            if self.random.random() < 0.3:
                warehouse_id = self.warehouse[lines[0]["product_id"]]
                delay = self.random.randint(0, 90)
                result.append(
                    make_event(
                        "logistics.movements", warehouse_id, "delivery.completed",
                        {"order_id": order_id, "warehouse_id": warehouse_id, "delay_minutes": delay},
                    )
                )

        if self.random.random() < self.receipt_rate:
            result += self.move(self.random.choice(PRODUCT_IDS), self.random.randint(5, 20), "in")
        if self.bad_rate and self.random.random() < self.bad_rate:
            result += self.malformed()
        if self.random.random() < self.late_rate:
            late = iso(datetime.now(timezone.utc) - timedelta(minutes=self.late_minutes))
            for topic, key, event in result:
                event["occurred_at"] = late
        return result

    def malformed(self):
        return [
            make_event(
                "logistics.movements", 1, "warehouse.movement",
                {
                    "warehouse_id": 1, "product_id": 1, "movement": "in", "quantity": -5,
                    "occupied_units": self.occupied[1], "capacity_units": CAPACITY[1],
                },
            ),
            make_event("stock.events", 999, "stock.updated", {"product_id": 999, "warehouse_id": 1, "quantity": 50}),
        ]

    def move(self, product_id, quantity, movement):
        warehouse_id = self.warehouse[product_id]
        if movement == "out":
            quantity = min(quantity, self.stock[product_id])
            self.stock[product_id] -= quantity
            self.occupied[warehouse_id] -= quantity
        else:
            quantity = min(quantity, CAPACITY[warehouse_id] - self.occupied[warehouse_id])
            self.stock[product_id] += quantity
            self.occupied[warehouse_id] += quantity
        if quantity == 0:
            return []
        return [
            make_event(
                "stock.events", product_id, "stock.updated",
                {"product_id": product_id, "warehouse_id": warehouse_id, "quantity": self.stock[product_id]},
            ),
            make_event(
                "logistics.movements", warehouse_id, "warehouse.movement",
                {
                    "warehouse_id": warehouse_id, "product_id": product_id, "movement": movement, "quantity": quantity,
                    "occupied_units": self.occupied[warehouse_id], "capacity_units": CAPACITY[warehouse_id],
                },
            ),
        ]
