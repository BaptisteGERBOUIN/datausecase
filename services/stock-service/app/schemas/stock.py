from pydantic import BaseModel, Field

class StockItem(BaseModel):
    product_id : int
    warehouse_id : int
    quantity : int = Field(ge=0)
