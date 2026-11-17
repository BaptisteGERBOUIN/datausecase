"""Logique métier du stock d'un produit.

Le service décide QUE c'est une erreur (produit sans stock) ;
il ne décide pas COMMENT on la renvoie (404, JSON) : c'est le rôle de app/exceptions.
"""
from sqlalchemy.orm import Session

from app.exceptions import StockNotFoundError
from app.repositories import stock_repository
from app.schemas.stock import StockItem


def get_stock(session: Session, product_id: int) -> StockItem:
    stock = stock_repository.get_by_product_id(session, product_id)
    # TODO A1-5 : si stock est None → lever StockNotFoundError avec un message lisible,
    #   ex. f"Aucun stock pour le produit {product_id}"
    #   Sinon → renvoyer un StockItem construit à partir de stock (3 champs).
    if stock == None:
        raise StockNotFoundError(f"Aucun stock pour le produit {product_id}")
    else:
        return StockItem(product_id = stock.product_id, warehouse_id=stock.warehouse_id, quantity=stock.quantity)
    
