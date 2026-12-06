"""Point d'entrée du service Auth : crée l'application FastAPI."""
import logging

from fastapi import FastAPI

from app.core.config import settings
from app.exceptions import register_exception_handlers
from app.routers import admin, auth

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="Market - service Auth", version="1.0.0")
register_exception_handlers(app)


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    return {"service": settings.service_name, "status": "ok"}


app.include_router(auth.router)
app.include_router(admin.router)
