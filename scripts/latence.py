import json
import os
import random
import sys
import time
import uuid
from datetime import datetime, timezone

from confluent_kafka import Consumer, Producer

SERVERS = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
SAMPLES = int(sys.argv[1]) if len(sys.argv) > 1 else 40
REFRESH = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
LIMIT = 30.0

producer = Producer({"bootstrap.servers": SERVERS, "acks": "all"})
consumer = Consumer({"bootstrap.servers": SERVERS, "group.id": f"latence-{uuid.uuid4()}", "auto.offset.reset": "latest"})
consumer.subscribe(["alerts"])
while not consumer.assignment():
    consumer.poll(0.2)
time.sleep(2)


def measure(warehouse_id):
    event = {
        "event_id": str(uuid.uuid4()),
        "type": "warehouse.movement",
        "occurred_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "payload": {
            "warehouse_id": warehouse_id, "product_id": 1, "movement": "in", "quantity": 1,
            "occupied_units": 95, "capacity_units": 100, "source": "generator",
        },
    }
    started = time.monotonic()
    producer.produce("logistics.movements", key=str(warehouse_id), value=json.dumps(event))
    producer.flush(5)
    while time.monotonic() - started < LIMIT:
        message = consumer.poll(0.05)
        if message and not message.error() and json.loads(message.value())["entity"] == f"warehouse:{warehouse_id}":
            return time.monotonic() - started
    return None


def percentile(values, rank):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(rank * (len(ordered) - 1)))]


base = 90000 + int(time.time()) % 9000
delays = []
while measure(base - 1) is None:
    pass
for number in range(SAMPLES):
    delay = measure(base + number)
    if delay is not None:
        delays.append(delay)
    time.sleep(random.uniform(1, 4))

if not delays:
    sys.exit("aucune alerte reçue")

draws = random.Random(1)
screen = [delay + draws.uniform(0, REFRESH) for delay in delays for _ in range(500)]
print(f"mesures : {len(delays)} sur {SAMPLES}")
print(f"événement -> alerte  : médiane {percentile(delays, 0.5):.1f} s, p95 {percentile(delays, 0.95):.1f} s, max {max(delays):.1f} s")
print(f"événement -> écran   : p95 {percentile(screen, 0.95):.1f} s (écran rafraîchi toutes les {REFRESH:g} s, calculé)")
