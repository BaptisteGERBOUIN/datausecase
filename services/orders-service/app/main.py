"""Point d'entrée du service Commandes : crée l'application FastAPI."""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.clients import catalog_client, payment_client, stock_client
from app.core import events
from app.core.config import settings
from app.exceptions import register_exception_handlers
from app.routers import orders
from app.services.recovery import recovery_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(recovery_loop())
    yield
    task.cancel()
    events.flush()


app = FastAPI(title="Market - service Commandes", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    clients = (catalog_client.client, stock_client.client, payment_client.client)
    circuits = {client.name: client.breaker.state for client in clients}
    return {"service": settings.service_name, "status": "ok", "circuits": circuits}


app.include_router(orders.router)
