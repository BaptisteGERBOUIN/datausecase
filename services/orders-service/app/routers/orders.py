from fastapi import APIRouter, Depends, Header, Path, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.order import OrderOut, OrderRequest, OrderStatus
from app.services import order_service

router = APIRouter(prefix="/v1", tags=["commandes"])


@router.get("/orders", response_model=list[OrderOut], summary="Lister les commandes récentes")
def list_orders(
    status: OrderStatus | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[OrderOut]:
    return order_service.list_orders(session, status, limit)


@router.post("/orders", response_model=OrderOut, status_code=201, summary="Créer une commande")
def create_order(
    body: OrderRequest,
    response: Response,
    idempotency_key: str = Header(min_length=1, max_length=100),
    session: Session = Depends(get_session),
) -> OrderOut:
    order, created = order_service.create_order(session, idempotency_key, body)
    if not created:
        response.status_code = 200
    return order


@router.get("/orders/{order_id}", response_model=OrderOut, summary="Lire une commande")
def get_order(order_id: int = Path(ge=1), session: Session = Depends(get_session)) -> OrderOut:
    return order_service.get_order(session, order_id)
