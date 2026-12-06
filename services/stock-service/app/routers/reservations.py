from fastapi import APIRouter, Depends, Path, Response
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.reservation import ReservationOut, ReservationRequest
from app.security.auth import require_role
from app.services import reservation_service

router = APIRouter(prefix="/v1", tags=["réservations"])


@router.post(
    "/reservations",
    dependencies=[Depends(require_role("admin", "service_account"))],
    response_model=ReservationOut, status_code=201, summary="Réserver le stock d'une commande",
)
def reserve(
    body: ReservationRequest,
    response: Response,
    session: Session = Depends(get_session),
) -> ReservationOut:
    reservation, created = reservation_service.reserve(session, body)
    if not created:
        response.status_code = 200
    return reservation


@router.post(
    "/reservations/{order_id}/release",
    dependencies=[Depends(require_role("admin", "service_account"))],
    response_model=ReservationOut, summary="Rendre le stock d'une commande",
)
def release(
    order_id: int = Path(ge=1),
    session: Session = Depends(get_session),
) -> ReservationOut:
    return reservation_service.release(session, order_id)
