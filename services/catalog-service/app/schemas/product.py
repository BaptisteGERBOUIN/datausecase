from enum import Enum

import strawberry
from strawberry.scalars import JSON


@strawberry.enum
class ProductStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


@strawberry.type
class Product:
    product_id: int
    name: str
    category: str
    price_cents: int
    status: ProductStatus
    attributes: JSON


@strawberry.input
class ProductInput:
    name: str
    category: str
    price_cents: int
    attributes: JSON


@strawberry.input
class ProductUpdate:
    name: str | None = None
    price_cents: int | None = None
    attributes: JSON | None = None


def to_product(document: dict) -> Product:
    return Product(
        product_id=document["product_id"],
        name=document["name"],
        category=document["category"],
        price_cents=document["price_cents"],
        status=ProductStatus(document["status"]),
        attributes=document["attributes"],
    )
