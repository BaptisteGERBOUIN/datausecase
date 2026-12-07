from fastapi import APIRouter, Depends

from app.schemas.dashboard import Component, Logistics, Summary
from app.security.auth import Caller, require_role
from app.services import dashboard, health

router = APIRouter(prefix="/v1/dashboard", tags=["tableau de bord"])

readers = require_role("admin", "catalog_manager", "analyst", "logistics")
warehouse_readers = require_role("admin", "analyst", "logistics")


@router.get("/summary", response_model=Summary, summary="Vue d'ensemble")
def summary(caller: Caller = Depends(readers)):
    return dashboard.summary(caller.token)


@router.get("/logistics", response_model=Logistics, summary="Logistique")
def logistics(caller: Caller = Depends(warehouse_readers)):
    return dashboard.logistics(caller.token)


@router.get("/health", response_model=list[Component], summary="Santé de la plateforme",
            dependencies=[Depends(readers)])
def platform_health():
    return health.platform()
