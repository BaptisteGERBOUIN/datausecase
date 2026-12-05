from pydantic import BaseModel, Field


class PaymentRequest(BaseModel):
    order_id: int = Field(ge=1)
    amount_cents: int = Field(ge=0)


class PaymentOut(BaseModel):
    order_id: int
    amount_cents: int
    status: str
