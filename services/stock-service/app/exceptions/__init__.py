"""Erreurs métier du service et leur traduction en réponse HTTP.

Règle du contrat (schéma Error de stock-service.yaml) : TOUTE erreur renvoie
    {"code": "STOCK_NOT_FOUND", "message": "Aucun stock pour le produit 999"}
- code    : stable, lu par un PROGRAMME (orders-service teste code == "INSUFFICIENT_STOCK")
- message : lu par un HUMAIN (logs, écran)

Le service lève une exception Python (il ne connaît pas HTTP) ;
le gestionnaire ci-dessous la transforme en réponse JSON avec le bon statut.
"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Classe mère : chaque erreur métier précise son statut HTTP et son code."""

    status_code = 400
    code = "BAD_REQUEST"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class StockNotFoundError(AppError):
    status_code = 404
    code = "STOCK_NOT_FOUND"


class WarehouseNotFoundError(AppError):
    status_code = 404
    code = "WAREHOUSE_NOT_FOUND"


class InsufficientStockError(AppError):
    status_code = 409
    code = "INSUFFICIENT_STOCK"


class ReservationNotFoundError(AppError):
    status_code = 404
    code = "RESERVATION_NOT_FOUND"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"


def register_exception_handlers(app: FastAPI) -> None:
    """À appeler une fois dans main.py : branche les gestionnaires sur l'application."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,                          # ex. 404
            content={"code": exc.code, "message": exc.message},   # format du contrat
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Par défaut FastAPI renvoie {"detail": [...]} : on le remet au format du contrat.
        first = exc.errors()[0]
        field = ".".join(str(part) for part in first["loc"])
        return JSONResponse(
            status_code=422,
            content={"code": "VALIDATION_ERROR", "message": f"{field} : {first['msg']}"},
        )
