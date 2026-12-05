import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.database import new_session
from app.repositories import order_repository
from app.services import saga

logger = logging.getLogger("recovery")

INTERVAL_SECONDS = 30
STALE_AFTER = timedelta(seconds=60)


def recover(session: Session) -> int:
    orders = order_repository.list_to_recover(session, datetime.now(timezone.utc) - STALE_AFTER)
    for order in orders:
        if order.status == "compensation_en_attente":
            saga.compensate(session, order, order.failure_reason)
        else:
            saga.run(session, order)
    return len(orders)


def recover_once() -> None:
    with new_session() as session:
        recover(session)


async def recovery_loop() -> None:
    while True:
        await asyncio.sleep(INTERVAL_SECONDS)
        try:
            await asyncio.to_thread(recover_once)
        except Exception:
            logger.exception("reprise des commandes en échec")
