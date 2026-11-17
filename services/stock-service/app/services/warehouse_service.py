"""Logique métier des entrepôts (= le "service" en Java).

Le service ne connaît ni HTTP ni SQL : il demande les données au repository,
applique les règles métier (ici, le taux de remplissage) et renvoie des schémas.
"""
from sqlalchemy.orm import Session

from app.repositories import warehouse_repository
from app.schemas.warehouse import WarehouseOut


def compute_fill_rate(used_units: int, capacity_units: int) -> float:
    """Taux de remplissage : 0.85 = 85 %. Un entrepôt de capacité 0 est à 0 (pas de division par zéro)."""
    if capacity_units <= 0:
        return 0.0
    return round(used_units / capacity_units, 4)


def list_warehouses(session: Session) -> list[WarehouseOut]:
    rows = warehouse_repository.list_with_used_units(session)
    return [
        WarehouseOut(
            id=warehouse.id,
            name=warehouse.name,
            capacity_units=warehouse.capacity_units,
            used_units=used,
            fill_rate=compute_fill_rate(used, warehouse.capacity_units),
        )
        for warehouse, used in rows
    ]
