"""Point d'entrée du service Catalogue : crée l'application FastAPI."""
import logging

from fastapi import FastAPI

from app.core.config import settings
from app.routers import graphql

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="Market - service Catalogue", version="1.0.0")


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


app.include_router(graphql.router, prefix="/v1/graphql")
