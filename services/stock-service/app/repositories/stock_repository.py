"""Accès à la table inventory.stock. Seul endroit où l'on parle SQL pour le stock."""
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.inventory import Stock


def get_by_product_id(session: Session, product_id: int) -> Stock | None:
    """La ligne de stock du produit, ou None si elle n'existe pas.

    SQL équivalent :
        SELECT * FROM inventory.stock WHERE product_id = :product_id;

    product_id est la clé primaire de Stock : session.get(Modèle, clé) fait exactement ça et renvoie None (pas d'exception) si rien ne correspond.
    """
    return session.get(Stock, product_id)


def list_all(session: Session) -> list[Stock]:
    return list(session.scalars(select(Stock).order_by(Stock.product_id)))


def upsert(session: Session, product_id: int, warehouse_id: int, quantity: int) -> None:
    query = insert(Stock).values(product_id=product_id, warehouse_id=warehouse_id, quantity=quantity)
    query = query.on_conflict_do_update(
        index_elements=[Stock.product_id],
        set_={"warehouse_id": warehouse_id, "quantity": quantity},
    )
    session.execute(query)
