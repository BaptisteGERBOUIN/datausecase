"""Routes HTTP du stock par produit : /v1/inventory/{product_id}."""
from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.stock import StockItem, StockUpdate
from app.security.auth import require_role
from app.services import stock_service

router = APIRouter(prefix="/v1", tags=["stock"])

@router.get(
    "/inventory",
    dependencies=[Depends(require_role("admin", "catalog_manager", "analyst", "logistics", "service_account"))],
    response_model=list[StockItem], summary="Stock de tous les produits",
)
def list_stock(session: Session = Depends(get_session)) -> list[StockItem]:
    return stock_service.list_stock(session)


@router.get(
    "/inventory/{product_id}",
    dependencies=[Depends(require_role("admin", "catalog_manager", "analyst", "logistics", "service_account"))],
    response_model=StockItem, summary="Stock d'un produit",
)
def get_stock(
    product_id: int = Path(ge=1),
    session: Session = Depends(get_session), # ici, on demande à FastAPI de fournir une connexion à la base, puis de la fermer
) -> StockItem:
    return stock_service.get_stock(session, product_id)


@router.put(
    "/inventory/{product_id}",
    dependencies=[Depends(require_role("admin", "logistics", "service_account"))],
    response_model=StockItem, summary="Définir le stock d'un produit",
)
def set_stock(
    body: StockUpdate,
    product_id: int = Path(ge=1),
    session: Session = Depends(get_session),
) -> StockItem:
    return stock_service.set_stock(session, product_id, body)
