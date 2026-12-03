"""Logique métier du stock d'un produit. Est-ce su'on a le droit selon les règles?
"""
from sqlalchemy.orm import Session

from app.exceptions import StockNotFoundError
from app.repositories import stock_repository
from app.schemas.stock import StockItem


def get_stock(session: Session, product_id: int) -> StockItem:
    stock = stock_repository.get_by_product_id(session, product_id)
    if stock is None:
        raise StockNotFoundError(f"Aucun stock pour le produit {product_id}")
    return StockItem(product_id=stock.product_id, warehouse_id=stock.warehouse_id, quantity=stock.quantity)
