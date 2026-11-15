"""Formes de données échangées avec le client (= les "dto" en Java).

Elles recopient le contrat : contracts/openapi/stock-service.yaml, schéma Warehouse.
Pydantic vérifie les types à la sortie : si le code renvoie autre chose
que ce que promet le contrat, FastAPI lève une erreur au lieu de mentir au client.
"""
from pydantic import BaseModel, Field


class WarehouseOut(BaseModel):
    # TODO A : recopier les 5 champs du schéma Warehouse du contrat (stock-service.yaml).
    #   Types Python : integer → int, string → str, number → float.
    #   "minimum: 0" du contrat → Field(ge=0)   (ge = greater or equal, ≥)
    #   Exemple pour le 1er champ :
    id: int
    name: str
    capacity_units: int = Field(ge=0, description='Nombre d\'éléments')
    used_units: int = Field(ge=0)
    fill_rate: float = Field(ge=0)
