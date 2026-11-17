"""Accès à la table inventory.stock. Seul endroit où l'on parle SQL pour le stock."""
from sqlalchemy.orm import Session

from app.models.inventory import Stock


def get_by_product_id(session: Session, product_id: int) -> Stock | None:
    """La ligne de stock du produit, ou None si elle n'existe pas.

    SQL équivalent :
        SELECT * FROM inventory.stock WHERE product_id = :product_id;

    product_id est la clé primaire de Stock : session.get(Modèle, clé) fait exactement ça
    et renvoie None (pas d'exception) si rien ne correspond.
    """
    # TODO A1-4 : une ligne.

    return session.get(Stock, product_id)
