"""Point d'entrée du service Commandes : crée l'application FastAPI."""
from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(title="Market - service Commandes", version="1.0.0")


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


# Les routers /v1/... seront branchés ici (app.include_router(...)).
