"""Point d'entrée du service Stock : crée l'application FastAPI."""
import logging

from fastapi import FastAPI

from app.core.config import settings
from app.exceptions import register_exception_handlers
from app.routers import inventory, reservations, warehouses

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="Market - service Stock", version="1.0.0")
register_exception_handlers(app)  # toutes les erreurs au format {code, message}


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


# Les routers /v1/... (un fichier par ressource dans app/routers/)
app.include_router(warehouses.router)
app.include_router(inventory.router)
app.include_router(reservations.router)
