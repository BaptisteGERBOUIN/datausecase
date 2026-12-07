"""Point d'entrée du service Paiement : crée l'application FastAPI."""
from fastapi import FastAPI

from app.core.config import settings
from app.core.observability import setup_observability
from app.exceptions import register_exception_handlers
from app.routers import payments


app = FastAPI(title="Market - service Paiement", version="1.0.0")
setup_observability(app, settings.service_name)
register_exception_handlers(app)


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


app.include_router(payments.router)
