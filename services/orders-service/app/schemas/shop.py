from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SESSION_PATTERN = r"^s-\d{6,12}$"


class ShopEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["page_view", "add_to_cart"]
    session_id: str = Field(pattern=SESSION_PATTERN)
    page: Literal["home", "product", "cart"] | None = None
    product_id: int | None = Field(default=None, ge=1)
    quantity: int | None = Field(default=None, ge=1, le=100)

    @model_validator(mode="after")
    def required_fields(self):
        if self.type == "page_view" and self.page is None:
            raise ValueError("page est obligatoire pour page_view")
        if self.type == "add_to_cart" and (self.product_id is None or self.quantity is None):
            raise ValueError("product_id et quantity sont obligatoires pour add_to_cart")
        return self


class Accepted(BaseModel):
    status: Literal["accepted"] = "accepted"
