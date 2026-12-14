import json
from pathlib import Path

OUTPUT = Path(__file__).parent / "dashboards" / "market.json"
DATASOURCE = {"type": "prometheus", "uid": "prometheus"}

ROWS = [
    ("Santé de la plateforme", [
        ("stat", "Composants disponibles", [("up", "{{service}}")], "updown", 24),
        ("table", "Alertes en cours", [('ALERTS{alertstate="firing"}', "{{alertname}}")], None, 24),
    ]),
    ("Services (exploitation)", [
        ("timeseries", "Requêtes par seconde", [("sum by (service) (rate(http_requests_total[1m]))", "{{service}}")], "reqps", 8),
        ("timeseries", "Taux d'erreur 5xx (cible < 1 %)",
         [('(sum by (service) (rate(http_requests_total{status=~"5.."}[1m])) or sum by (service) (rate(http_requests_total[1m])) * 0) / sum by (service) (rate(http_requests_total[1m]))', "{{service}}")],
         "percentunit", 8),
        ("timeseries", "Temps de réponse p95 (cible < 500 ms)",
         [("histogram_quantile(0.95, sum by (service, le) (rate(http_request_duration_seconds_bucket[1m])))", "{{service}}")], "s", 8),
        ("timeseries", "Circuit breaker : 0 fermé, 1 à moitié, 2 ouvert", [("circuit_breaker_state", "{{dependency}}")], None, 8),
        ("timeseries", "Réponses de la gateway par code (401, 429...)",
         [("sum by (code) (rate(kong_http_requests_total[1m]))", "{{code}}")], "reqps", 8),
        ("timeseries", "Commandes terminées par statut", [("sum by (status) (increase(orders_total[5m]))", "{{status}}")], None, 8),
    ]),
    ("Flux temps réel (admin, logistique)", [
        ("timeseries", "Brokers Kafka en ligne (3 attendus, quorum à 2)", [("kafka_brokers", "brokers")], None, 24),
        ("timeseries", "Débit Kafka (messages par seconde)",
         [('sum by (topic) (rate(kafka_topic_partition_current_offset{topic!~"__.*"}[1m]))', "{{topic}}")], "cps", 8),
        ("timeseries", "Retard de Spark en messages (cible < 1 000)", [("streaming_consumer_lag", "retard")], None, 8),
        ("timeseries", "Lignes traitées par seconde", [("streaming_processed_rows_per_second", "{{query}}")], None, 8),
        ("timeseries", "Âge de l'événement le plus ancien du lot (latence)", [("streaming_event_latency_seconds", "{{query}}")], "s", 12),
        ("timeseries", "Alertes métier émises (rupture, entrepôt, fraude)",
         [('sum by (query) (increase(streaming_output_rows_total{query=~"alerts_.*"}[5m]))', "{{query}}")], None, 12),
    ]),
    ("Paiement, analystes, catalogue", [
        ("timeseries", "Paiement : temps de réponse p99 (cible < 2 s)",
         [('histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{service="payment-service"}[1m])))', "p99")], "s", 8),
        ("timeseries", "Fraîcheur des ventes (cible < 60 s)",
         [('streaming_event_latency_seconds{query="metrics_orders"}', "âge")], "s", 8),
        ("timeseries", "Événements en retard écartés", [("sum by (query) (increase(streaming_late_rows_total[5m]))", "{{query}}")], None, 8),
        ("timeseries", "Catalogue : erreurs GraphQL", [("sum by (code) (increase(graphql_errors_total[5m]))", "{{code}}")], None, 12),
        ("timeseries", "Catalogue : temps de réponse p95",
         [('histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{service="catalog-service"}[1m])))', "p95")], "s", 12),
    ]),
]


def panel(identifier, kind, title, targets, unit, width, x, y):
    result = {
        "id": identifier,
        "type": kind,
        "title": title,
        "datasource": DATASOURCE,
        "gridPos": {"h": 4 if kind == "stat" else 7, "w": width, "x": x, "y": y},
        "targets": [
            {"refId": chr(65 + index), "expr": expr, "legendFormat": legend, "datasource": DATASOURCE,
             "instant": kind == "table", "format": "table" if kind == "table" else "time_series"}
            for index, (expr, legend) in enumerate(targets)
        ],
        "fieldConfig": {"defaults": {}, "overrides": []},
        "options": {},
    }
    if unit == "updown":
        result["fieldConfig"]["defaults"] = {
            "mappings": [{"type": "value", "options": {"1": {"text": "OK", "color": "green"}, "0": {"text": "EN PANNE", "color": "red"}}}],
            "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}]},
        }
        result["options"] = {"colorMode": "background", "textMode": "value_and_name", "reduceOptions": {"calcs": ["lastNotNull"]}}
    elif unit:
        result["fieldConfig"]["defaults"] = {"unit": unit}
    return result


def build():
    panels = []
    identifier = 1
    y = 0
    for row_title, items in ROWS:
        panels.append({"id": identifier, "type": "row", "title": row_title, "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}, "panels": []})
        identifier += 1
        y += 1
        x = 0
        height = 0
        for kind, title, targets, unit, width in items:
            if x + width > 24:
                x, y, height = 0, y + height, 0
            result = panel(identifier, kind, title, targets, unit, width, x, y)
            panels.append(result)
            identifier += 1
            x += width
            height = max(height, result["gridPos"]["h"])
        y += height
    return {
        "uid": "market", "title": "Market - observabilité", "tags": ["market"], "timezone": "browser",
        "refresh": "5s", "time": {"from": "now-15m", "to": "now"}, "schemaVersion": 39, "panels": panels,
    }


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)
