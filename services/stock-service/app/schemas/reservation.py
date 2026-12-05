from pydantic import BaseModel, Field, field_validator


class ReservationLine(BaseModel):
    product_id: int = Field(ge=1)
    quantity: int = Field(ge=1)


class ReservationRequest(BaseModel):
    order_id: int = Field(ge=1)
    items: list[ReservationLine] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def products_must_be_unique(cls, items):
        product_ids = [item.product_id for item in items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("un produit ne peut apparaître qu'une fois")
        return items


class ReservationOut(BaseModel):
    order_id: int
    status: str
    items: list[ReservationLine]
