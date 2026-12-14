import json
import logging
import uuid
from datetime import datetime, timezone

from confluent_kafka import Producer

from app.core.config import settings

logger = logging.getLogger("events")

_producer: Producer | None = None


def get_producer() -> Producer | None:
    global _producer
    if _producer is None and settings.kafka_bootstrap_servers:
        _producer = Producer(
            {
                "bootstrap.servers": settings.kafka_bootstrap_servers,
                "client.id": settings.service_name,
                "acks": "all",
                "enable.idempotence": True,
                "linger.ms": 5,
                "message.timeout.ms": 5000,
            }
        )
    return _producer


def delivery_report(error, message) -> None:
    if error is not None:
        logger.warning("événement perdu sur %s : %s", message.topic(), error)


def publish(topic: str, key: int | str, event_type: str, payload: dict, source: str | None = None) -> None:
    producer = get_producer()
    if producer is None:
        return
    event = {
        "event_id": str(uuid.uuid4()),
        "type": event_type,
        "occurred_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "payload": {**payload, "source": source or settings.service_name},
    }
    try:
        producer.produce(topic, key=str(key), value=json.dumps(event), on_delivery=delivery_report)
        producer.poll(0)
    except Exception as error:
        logger.warning("événement %s non envoyé : %s", event_type, error)


def flush() -> None:
    if _producer is not None:
        _producer.flush(3)
