"""Formes de données du stock d'un produit.

Elles recopient le contrat : contracts/openapi/stock-service.yaml, schémas StockItem (et StockUpdate à l'étape A2).
"""
from pydantic import BaseModel, Field


class StockItem(BaseModel):
    # TODO A1-3 : recopier les 3 champs de StockItem du contrat (comme pour WarehouseOut).
    #   "minimum: 0" → Field(ge=0)
    product_id : int
    warehouse_id : int
    quantity : int = Field(ge=0)
