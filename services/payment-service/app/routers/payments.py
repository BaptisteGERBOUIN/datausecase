from fastapi import APIRouter, Depends, Path, Response
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.payment import PaymentOut, PaymentRequest
from app.security.auth import require_role
from app.services import payment_service

router = APIRouter(prefix="/v1", tags=["paiements"])


@router.post(
    "/payments",
    dependencies=[Depends(require_role("admin", "service_account"))],
    response_model=PaymentOut, status_code=201, summary="Encaisser une commande",
)
def pay(
    body: PaymentRequest,
    response: Response,
    session: Session = Depends(get_session),
) -> PaymentOut:
    payment, created = payment_service.pay(session, body)
    if not created:
        response.status_code = 200
    return payment


@router.get(
    "/payments/{order_id}",
    dependencies=[Depends(require_role("admin", "service_account"))],
    response_model=PaymentOut, summary="Paiement d'une commande",
)
def get_payment(
    order_id: int = Path(ge=1),
    session: Session = Depends(get_session),
) -> PaymentOut:
    return payment_service.get_payment(session, order_id)
