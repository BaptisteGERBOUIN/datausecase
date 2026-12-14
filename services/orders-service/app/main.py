"""Point d'entrée du service Commandes : crée l'application FastAPI."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from prometheus_client import Gauge

from app.clients import auth_client, catalog_client, payment_client, stock_client
from app.core import events
from app.core.config import settings
from app.core.observability import setup_observability
from app.exceptions import register_exception_handlers
from app.routers import orders, shop
from app.services.recovery import recovery_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(recovery_loop())
    yield
    task.cancel()
    events.flush()


app = FastAPI(title="Market - service Commandes", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)
setup_observability(app, settings.service_name)
HTTPXClientInstrumentor().instrument()

BREAKER_STATES = {"closed": 0, "half_open": 1, "open": 2}
circuit_gauge = Gauge("circuit_breaker_state", "État du circuit : 0 fermé, 1 à moitié ouvert, 2 ouvert", ["dependency"])
CLIENTS = (auth_client.client, catalog_client.client, stock_client.client, payment_client.client)
for dependency in CLIENTS:
    circuit_gauge.labels(dependency.name).set_function(lambda client=dependency: BREAKER_STATES[client.breaker.state])


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    """Sonde de vie utilisée par docker-compose, la gateway et Prometheus."""
    circuits = {client.name: client.breaker.state for client in CLIENTS}
    return {"service": settings.service_name, "status": "ok", "circuits": circuits}


app.include_router(orders.router)
app.include_router(shop.router)
