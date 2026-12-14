"""Point d'entrée du service Catalogue : crée l'application FastAPI."""
from fastapi import FastAPI

from app.core.config import settings
from app.core.observability import setup_observability
from app.routers import graphql


app = FastAPI(title="Market - service Catalogue", version="1.0.0")
setup_observability(app, settings.service_name)


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


app.include_router(graphql.router, prefix="/v1/graphql")
app.include_router(graphql.public_router, prefix="/v1/public/graphql")
