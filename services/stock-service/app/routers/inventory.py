"""Routes HTTP du stock par produit : /v1/inventory/{product_id}."""
from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.stock import StockItem
from app.services import stock_service

router = APIRouter(prefix="/v1", tags=["stock"])


# Étape auth (plus tard) : rôles admin, analyst, logistics, service_account → 401/403
@router.get("/inventory/{product_id}", response_model=StockItem, summary="Stock d'un produit")
def get_stock(
    # TODO A1-6 : déclarer le paramètre d'URL product_id.
    #   - le nom doit être IDENTIQUE à celui entre accolades dans le chemin
    #   - type int  → "/v1/inventory/abc" sera refusé tout seul (422)
    #   - contrat "minimum: 1" → product_id: int = Path(ge=1)
    product_id: int = Path(ge=1),
    session: Session = Depends(get_session),
) -> StockItem:
    return stock_service.get_stock(session, product_id)
