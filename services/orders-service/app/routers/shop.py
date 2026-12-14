from fastapi import APIRouter

from app.core import events
from app.schemas.shop import Accepted, ShopEvent

router = APIRouter(prefix="/v1/shop", tags=["boutique"])


@router.post("/events", response_model=Accepted, status_code=202, summary="Signaler une visite ou un ajout au panier")
def record(body: ShopEvent) -> Accepted:
    if body.type == "page_view":
        payload = {"session_id": body.session_id, "page": body.page, "product_id": body.product_id}
    else:
        payload = {"session_id": body.session_id, "product_id": body.product_id, "quantity": body.quantity}
    events.publish("clickstream", body.session_id, body.type, payload, source="shop")
    return Accepted()
