import logging
import math

from app.clients import upstream

logger = logging.getLogger("health")

ERROR_LIMIT = 5.0
P95_LIMIT_MS = 1000.0
LAG_LIMIT = 1000
BROKERS = 3

SERVICES = [
    ("Commandes", "orders-service"),
    ("Catalogue", "catalog-service"),
    ("Paiement", "payment-service"),
    ("Stock", "stock-service"),
    ("Authentification", "auth-service"),
]

QUERIES = {
    "up": "sum by (service) (up)",
    "instances": "count by (service) (up)",
    "rps": "sum by (service) (rate(http_requests_total[1m]))",
    "errors": 'sum by (service) (rate(http_requests_total{status=~"5.."}[1m]))',
    "p95": "histogram_quantile(0.95, sum by (service, le) (rate(http_request_duration_seconds_bucket[1m])))",
    "gateway_rps": "sum(rate(kong_http_requests_total[1m]))",
    "gateway_errors": 'sum(rate(kong_http_requests_total{code=~"5.."}[1m]))',
    "gateway_p95": "histogram_quantile(0.95, sum by (le) (rate(kong_request_latency_ms_bucket[1m])))",
    "kafka_rps": 'sum(rate(kafka_topic_partition_current_offset{topic!~"__.*"}[1m]))',
    "lag": "streaming_consumer_lag",
    "brokers": "kafka_brokers",
}


def number(value) -> float | None:
    result = float(value)
    return None if math.isnan(result) or math.isinf(result) else result


def collect() -> dict:
    return {
        name: {row["metric"].get("service", ""): number(row["value"][1]) for row in upstream.prometheus(expression)}
        for name, expression in QUERIES.items()
    }


def single(values: dict) -> float | None:
    return next(iter(values.values()), None)


def component(name: str, up: bool, p95_ms, rps, errors, extra_problem: str = "", detail: str = "") -> dict:
    error_rate = round(100 * (errors or 0) / rps, 1) if rps else 0.0
    problems = []
    if error_rate > ERROR_LIMIT:
        problems.append(f"{error_rate} % d'erreurs")
    if p95_ms and p95_ms > P95_LIMIT_MS:
        problems.append("réponses lentes")
    if extra_problem:
        problems.append(extra_problem)
    status = "panne" if not up else "degrade" if problems else "ok"
    return {
        "name": name,
        "status": status,
        "p95_ms": round(p95_ms) if p95_ms is not None else None,
        "error_rate": error_rate if rps is not None else None,
        "throughput": round(rps, 1) if rps is not None else None,
        "detail": "ne répond plus" if not up else ", ".join(problems) or detail,
    }


def platform() -> list[dict]:
    try:
        data = collect()
    except upstream.UpstreamError as error:
        logger.warning("Prometheus indisponible : %s", error)
        names = ["API gateway", *[name for name, _ in SERVICES], "Pipeline Kafka"]
        return [
            {"name": name, "status": "inconnu", "p95_ms": None, "error_rate": None, "throughput": None,
             "detail": "Prometheus ne répond pas"}
            for name in names
        ]
    up = data["up"]
    result = [
        component(
            "API gateway", up.get("kong") == 1, single(data["gateway_p95"]),
            single(data["gateway_rps"]), single(data["gateway_errors"]),
        )
    ]
    for name, service in SERVICES:
        alive = up.get(service) or 0
        total = data.get("instances", {}).get(service) or 1
        missing = f"{alive:.0f} exemplaire sur {total:.0f}" if 0 < alive < total else ""
        p95 = data["p95"].get(service) and data["p95"][service] * 1000
        result.append(
            component(name, alive >= 1, p95, data["rps"].get(service), data["errors"].get(service), missing)
        )
    lag = single(data["lag"])
    pipeline_up = up.get("kafka") == 1 and up.get("spark-streaming") == 1
    brokers = single(data["brokers"])
    problems = []
    details = []
    if brokers is not None:
        details.append(f"{brokers:.0f} brokers sur {BROKERS}")
        if brokers < BROKERS:
            problems.append(details[-1])
    if lag is not None:
        details.append(f"retard : {lag:.0f} messages")
        if lag > LAG_LIMIT:
            problems.append(f"retard de {lag:.0f} messages")
    result.append(
        component("Pipeline Kafka", pipeline_up, None, single(data["kafka_rps"]), 0, ", ".join(problems), ", ".join(details))
    )
    return result
