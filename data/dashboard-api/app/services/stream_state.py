import json
import logging
import threading
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from confluent_kafka import Consumer

from app.core.config import settings

logger = logging.getLogger("stream")

KEPT = timedelta(hours=48)
PER_TYPE = 5


def parse_time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


class StreamState:
    def __init__(self):
        self.windows = {}
        self.alerts = {}
        self.lock = threading.Lock()
        self.stopped = threading.Event()

    def apply(self, topic: str, value: bytes) -> None:
        try:
            data = json.loads(value)
            start = parse_time(data["window_start"])
            with self.lock:
                if topic == "metrics.orders":
                    if start.second == 0:
                        self.windows[start] = data
                else:
                    self.alerts[data["alert_id"]] = data
        except (ValueError, KeyError, TypeError):
            logger.warning("message illisible sur %s", topic)

    def prune(self, now: datetime) -> None:
        with self.lock:
            self.windows = {start: data for start, data in self.windows.items() if now - start < KEPT}
            self.alerts = {
                key: data for key, data in self.alerts.items() if now - parse_time(data["window_start"]) < KEPT
            }

    def today(self, now: datetime) -> tuple[dict, list[dict]]:
        zone = ZoneInfo(settings.timezone)
        local_now = now.astimezone(zone)
        totals = {"orders": 0, "paid": 0, "cancelled": 0, "revenue_cents": 0}
        hours = {hour: 0 for hour in range(local_now.hour + 1)}
        with self.lock:
            windows = list(self.windows.items())
        for start, data in windows:
            local = start.astimezone(zone)
            if local.date() != local_now.date():
                continue
            totals["orders"] += data["created"]
            totals["paid"] += data["paid"]
            totals["cancelled"] += data["cancelled"]
            totals["revenue_cents"] += data["revenue_cents"]
            hours[local.hour] = hours.get(local.hour, 0) + data["created"]
        totals["average_basket_cents"] = round(totals["revenue_cents"] / totals["paid"]) if totals["paid"] else 0
        return totals, [{"hour": hour, "orders": orders} for hour, orders in sorted(hours.items())]

    def latest_alerts(self, types: tuple = (), per_type: int = PER_TYPE) -> list[dict]:
        with self.lock:
            alerts = list(self.alerts.values())
        alerts.sort(key=lambda alert: parse_time(alert["window_start"]), reverse=True)
        counts = {}
        result = []
        for alert in alerts:
            if types and alert["type"] not in types:
                continue
            counts[alert["type"]] = counts.get(alert["type"], 0) + 1
            if counts[alert["type"]] <= per_type:
                result.append(alert)
        return result

    def consume(self) -> None:
        consumer = Consumer(
            {
                "bootstrap.servers": settings.kafka_bootstrap_servers,
                "group.id": f"dashboard-{uuid.uuid4()}",
                "auto.offset.reset": "earliest",
                "enable.auto.commit": False,
            }
        )
        consumer.subscribe(["metrics.orders", "alerts"])
        pruned_at = datetime.now(timezone.utc)
        while not self.stopped.is_set():
            for message in consumer.consume(500, timeout=1.0):
                if message.error() is None:
                    self.apply(message.topic(), message.value())
            now = datetime.now(timezone.utc)
            if now - pruned_at > timedelta(minutes=10):
                self.prune(now)
                pruned_at = now
        consumer.close()


state = StreamState()
