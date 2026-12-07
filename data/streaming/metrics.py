from datetime import datetime, timedelta

from prometheus_client import Counter, Gauge

INPUT_RATE = Gauge("streaming_input_rows_per_second", "Lignes reçues par seconde", ["query"])
PROCESS_RATE = Gauge("streaming_processed_rows_per_second", "Lignes traitées par seconde", ["query"])
OFFSET = Gauge("streaming_processed_offset", "Position atteinte dans un topic", ["query", "topic"])
LATENCY = Gauge("streaming_event_latency_seconds", "Âge de l'événement le plus ancien du lot à la fin du traitement", ["query"])
OUTPUT_ROWS = Counter("streaming_output_rows_total", "Lignes écrites dans Kafka", ["query"])
LATE_ROWS = Counter("streaming_late_rows_total", "Lignes écartées par le filigrane", ["query"])


def parse_time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def record(query, progress):
    INPUT_RATE.labels(query).set(progress.get("inputRowsPerSecond") or 0)
    PROCESS_RATE.labels(query).set(progress.get("processedRowsPerSecond") or 0)
    for topic, partitions in (progress["sources"][0].get("endOffset") or {}).items():
        OFFSET.labels(query, topic).set(sum(partitions.values()))
    OUTPUT_ROWS.labels(query).inc(max(progress["sink"].get("numOutputRows", 0), 0))
    LATE_ROWS.labels(query).inc(sum(state.get("numRowsDroppedByWatermark", 0) for state in progress.get("stateOperators", [])))
    oldest = progress.get("eventTime", {}).get("min")
    if progress.get("numInputRows") and oldest:
        duration = progress.get("durationMs", {}).get("triggerExecution", 0)
        finished = parse_time(progress["timestamp"]) + timedelta(milliseconds=duration)
        LATENCY.labels(query).set(max((finished - parse_time(oldest)).total_seconds(), 0))
