from pydantic import BaseModel, Field

class StockItem(BaseModel):
    product_id : int
    warehouse_id : int
    quantity : int = Field(ge=0)

class StockUpdate(BaseModel):
    warehouse_id : int = Field(ge=1)
    quantity : int = Field(ge=0)
