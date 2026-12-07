"""Logique métier du stock d'un produit. Est-ce su'on a le droit selon les règles?
"""
from sqlalchemy.orm import Session

from app.exceptions import StockNotFoundError, WarehouseNotFoundError
from app.repositories import stock_repository, warehouse_repository
from app.schemas.stock import StockItem, StockUpdate


def get_stock(session: Session, product_id: int) -> StockItem:
    stock = stock_repository.get_by_product_id(session, product_id)
    if stock is None:
        raise StockNotFoundError(f"Aucun stock pour le produit {product_id}")
    return StockItem(product_id=stock.product_id, warehouse_id=stock.warehouse_id, quantity=stock.quantity)


def list_stock(session: Session) -> list[StockItem]:
    return [
        StockItem(product_id=stock.product_id, warehouse_id=stock.warehouse_id, quantity=stock.quantity)
        for stock in stock_repository.list_all(session)
    ]


def set_stock(session: Session, product_id: int, update: StockUpdate) -> StockItem:
    if not warehouse_repository.exists(session, update.warehouse_id):
        raise WarehouseNotFoundError(f"Aucun entrepôt avec l'id {update.warehouse_id}")
    stock_repository.upsert(session, product_id, update.warehouse_id, update.quantity)
    session.commit() # ici on met le commit car le service sait quand l'opétation est complete
    return StockItem(product_id=product_id, warehouse_id=update.warehouse_id, quantity=update.quantity)
