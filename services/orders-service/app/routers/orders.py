from fastapi import APIRouter, Depends, Header, Path, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.order import OrderOut, OrderRequest, OrderStatus, StatusChange
from app.security.auth import require_role
from app.services import order_service

router = APIRouter(prefix="/v1", tags=["commandes"])


@router.get(
    "/orders",
    dependencies=[Depends(require_role("admin", "analyst", "logistics", "service_account"))],
    response_model=list[OrderOut], summary="Lister les commandes récentes",
)
def list_orders(
    status: OrderStatus | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    product_id: int | None = Query(default=None, ge=1),
    session: Session = Depends(get_session),
) -> list[OrderOut]:
    return order_service.list_orders(session, status, limit, product_id)


@router.post(
    "/orders",
    dependencies=[Depends(require_role("admin", "service_account"))],
    response_model=OrderOut, status_code=201, summary="Créer une commande",
)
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


@router.get(
    "/orders/{order_id}",
    dependencies=[Depends(require_role("admin", "analyst", "logistics", "service_account"))],
    response_model=OrderOut, summary="Lire une commande",
)
def get_order(order_id: int = Path(ge=1), session: Session = Depends(get_session)) -> OrderOut:
    return order_service.get_order(session, order_id)


@router.patch(
    "/orders/{order_id}/status",
    dependencies=[Depends(require_role("admin", "logistics"))],
    response_model=OrderOut, summary="Faire avancer la préparation d'une commande",
)
def change_status(
    body: StatusChange, order_id: int = Path(ge=1), session: Session = Depends(get_session)
) -> OrderOut:
    return order_service.change_status(session, order_id, body.status)
