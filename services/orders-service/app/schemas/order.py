from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

OrderStatus = Literal[
    "en_attente", "payee", "en_preparation", "livree", "paiement_echec", "annulee", "compensation_en_attente"
]


class StatusChange(BaseModel):
    status: Literal["en_preparation", "livree"]


class OrderRequestLine(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1)


class OrderRequest(BaseModel):
    customer_id: int | None = Field(default=None, ge=1)
    items: list[OrderRequestLine] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def products_must_be_unique(cls, items):
        product_ids = [item.product_id for item in items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("un produit ne peut apparaître qu'une fois")
        return items


class OrderLine(BaseModel):
    product_id: int
    product_name: str | None = None
    quantity: int
    unit_price_cents: int


class OrderOut(BaseModel):
    id: int
    reference: str
    customer_id: int
    customer_name: str
    status: OrderStatus
    failure_reason: str | None = None
    total_cents: int
    created_at: datetime
    items: list[OrderLine]
