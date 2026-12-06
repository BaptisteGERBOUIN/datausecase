"""Routes HTTP des entrepôts (= le "controller" en Java).

Le router ne fait que trois choses : recevoir la requête, appeler le service,
renvoyer la réponse. Aucune règle métier, aucun SQL ici.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.warehouse import WarehouseOut
from app.security.auth import require_role
from app.services import warehouse_service

# prefix="/v1" : toutes les routes de ce fichier commencent par /v1 (versionnement)
router = APIRouter(prefix="/v1", tags=["entrepôts"])

@router.get(
    "/warehouses",
    dependencies=[Depends(require_role("admin", "analyst", "logistics"))],
    response_model=list[WarehouseOut], summary="Récupérer la liste d'entrepôts",
)
def list_warehouses(session: Session = Depends(get_session)) -> list[WarehouseOut]:
    return warehouse_service.list_warehouses(session)
