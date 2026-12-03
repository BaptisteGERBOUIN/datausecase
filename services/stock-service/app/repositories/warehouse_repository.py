"""Accès à la base pour les entrepôts

Règle : SEUL le repository écrit des requêtes SQL. Il renvoie des données
brutes ; il ne calcule rien de "métier" (c'est le rôle de la couche services).
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.inventory import Stock, Warehouse


def list_with_used_units(session: Session) -> list[tuple[Warehouse, int]]:
    """Chaque entrepôt avec la somme des quantités qu'il contient.

    SQL équivalent :
        SELECT w.*, COALESCE(SUM(s.quantity), 0) AS used_units
        FROM inventory.warehouses w
        LEFT JOIN inventory.stock s ON s.warehouse_id = w.id
        GROUP BY w.id
        ORDER BY w.id;

    LEFT JOIN : garde aussi les entrepôts VIDES (aucune ligne de stock).
    COALESCE : pour eux, SUM vaut NULL ; on le remplace par 0.
    """
    used_units = func.coalesce(func.sum(Stock.quantity), 0)
    query = (
        select(Warehouse, used_units)
        .outerjoin(Stock, Stock.warehouse_id == Warehouse.id)  # LEFT JOIN
        .group_by(Warehouse.id)
        .order_by(Warehouse.id)
    )
    return [(warehouse, used) for warehouse, used in session.execute(query).all()]


def exists(session: Session, warehouse_id: int) -> bool:
    return session.get(Warehouse, warehouse_id) is not None
