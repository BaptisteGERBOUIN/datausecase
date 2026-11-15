"""Point d'entrée du service Stock : crée l'application FastAPI."""
from fastapi import FastAPI

from app.core.config import settings
from app.routers import warehouses

app = FastAPI(title="Market - service Stock", version="1.0.0")


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


# Les routers /v1/... (un fichier par ressource dans app/routers/)
app.include_router(warehouses.router)
