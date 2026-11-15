"""Routes HTTP des entrepôts (= le "controller" en Java).

Le router ne fait que trois choses : recevoir la requête, appeler le service,
renvoyer la réponse. Aucune règle métier, aucun SQL ici.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.warehouse import WarehouseOut
from app.services import warehouse_service

# prefix="/v1" : toutes les routes de ce fichier commencent par /v1 (versionnement)
router = APIRouter(prefix="/v1", tags=["entrepôts"])


# TODO D : déclarer la route GET /v1/warehouses.
#   1) décorateur : @router.get("<chemin>", response_model=..., summary="...")
#      - chemin : le prefix "/v1" est déjà ajouté par le router, ne le répète pas
#      - response_model : le contrat renvoie une LISTE de Warehouse → list[WarehouseOut]
#   2) fonction : reçoit la session avec  session: Session = Depends(get_session)
#      et renvoie le résultat de warehouse_service.list_warehouses(session)
#   (plus tard, étape auth : réserver aux rôles admin, analyst, logistics → 401/403)

@router.get("/warehouses", response_model=list[WarehouseOut], summary="Récupérer la liste d'entrepôts")
def list_warehouses(session: Session = Depends(get_session)) -> list[WarehouseOut]:
    return warehouse_service.list_warehouses(session)
