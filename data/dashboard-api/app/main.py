import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.observability import setup_observability
from app.exceptions import register_exception_handlers
from app.routers import dashboard
from app.services.stream_state import state


@asynccontextmanager
async def lifespan(app: FastAPI):
    thread = None
    if settings.kafka_bootstrap_servers:
        thread = threading.Thread(target=state.consume, daemon=True)
        thread.start()
    yield
    state.stopped.set()
    if thread:
        thread.join(timeout=5)


app = FastAPI(title="Market - dashboard-api", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)
setup_observability(app, settings.service_name)


@app.get("/health", tags=["observabilité"])
def health() -> dict:
    return {"service": settings.service_name, "status": "ok"}


app.include_router(dashboard.router)
