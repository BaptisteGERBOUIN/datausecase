import argparse
import json
import logging
import os
import time
import urllib.request

from confluent_kafka import Producer

from events import PRODUCT_IDS, Shop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("generator")

MODES = {
    "normal": {"orders_per_second": 2, "refusal_rate": 0.05, "receipt_rate": 0.3, "abandon_rate": 0.02},
    "rush": {"orders_per_second": 20, "refusal_rate": 0.25, "receipt_rate": 0.45, "abandon_rate": 0.01},
}


def load_stock():
    url = os.environ.get("STOCK_URL")
    key = os.environ.get("ORDERS_API_KEY")
    if not url or not key:
        return None
    stock = {}
    try:
        for product_id in PRODUCT_IDS:
            request = urllib.request.Request(f"{url}/v1/inventory/{product_id}", headers={"X-API-Key": key})
            with urllib.request.urlopen(request, timeout=3) as response:
                item = json.load(response)
            stock[product_id] = (item["warehouse_id"], item["quantity"])
    except Exception as error:
        logger.warning("stock réel illisible (%s), stock par défaut utilisé", error)
        return None
    logger.info("stock initial lu dans stock-service : %s produits", len(stock))
    return stock


def main():
    parser = argparse.ArgumentParser(description="Générateur de trafic Market")
    parser.add_argument("--mode", choices=MODES, default="normal")
    parser.add_argument("--duration", type=int, default=0, help="secondes, 0 = sans fin")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--late-rate", type=float, default=0.0, help="part des commandes dont les événements arrivent en retard")
    parser.add_argument("--late-minutes", type=int, default=10, help="retard des événements, en minutes")
    parser.add_argument("--bad-rate", type=float, default=0.0, help="part des commandes accompagnées d'événements mal formés")
    args = parser.parse_args()

    mode = MODES[args.mode]
    producer = Producer(
        {
            "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP_SERVERS"],
            "client.id": "generator",
            "acks": "all",
            "enable.idempotence": True,
            "linger.ms": 20,
            "message.timeout.ms": 5000,
        }
    )
    shop = Shop(mode["refusal_rate"], mode["receipt_rate"], args.seed, args.late_rate, args.late_minutes, load_stock(), args.bad_rate, mode["abandon_rate"])
    result = {"delivered": 0, "failed": 0}

    def delivery_report(error, message):
        if error is None:
            result["delivered"] += 1
        else:
            result["failed"] += 1
            logger.warning("message perdu sur %s : %s", message.topic(), error)

    logger.info("mode %s : %s commandes par seconde", args.mode, mode["orders_per_second"])
    started = time.time()
    last_report = started
    sent = 0
    while args.duration == 0 or time.time() - started < args.duration:
        for topic, key, event in shop.new_order():
            producer.produce(topic, key=key, value=json.dumps(event), on_delivery=delivery_report)
            sent += 1
        producer.poll(0)
        if time.time() - last_report >= 10:
            logger.info("%s envoyés, %s livrés, %s échecs", sent, result["delivered"], result["failed"])
            last_report = time.time()
        time.sleep(1 / mode["orders_per_second"])

    producer.flush(10)
    logger.info("terminé : %s envoyés, %s livrés, %s échecs", sent, result["delivered"], result["failed"])


if __name__ == "__main__":
    main()
