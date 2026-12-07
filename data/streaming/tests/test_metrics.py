from prometheus_client import REGISTRY

import metrics


def value(name, **labels):
    return REGISTRY.get_sample_value(name, labels)


def test_les_mesures_d_un_lot_sont_exposees():
    progress = {
        "timestamp": "2026-12-07T10:00:10.000Z",
        "durationMs": {"triggerExecution": 2000},
        "numInputRows": 40,
        "inputRowsPerSecond": 8.0,
        "processedRowsPerSecond": 20.0,
        "eventTime": {"min": "2026-12-07T10:00:05.000Z"},
        "sources": [{"endOffset": {"orders.events": {"0": 10, "1": 15}}}],
        "sink": {"numOutputRows": 3},
        "stateOperators": [{"numRowsDroppedByWatermark": 2}, {"numRowsDroppedByWatermark": 1}],
    }
    metrics.record("essai", progress)
    assert value("streaming_processed_rows_per_second", query="essai") == 20.0
    assert value("streaming_processed_offset", query="essai", topic="orders.events") == 25
    assert value("streaming_event_latency_seconds", query="essai") == 7.0
    assert value("streaming_output_rows_total", query="essai") == 3
    assert value("streaming_late_rows_total", query="essai") == 3


def test_un_lot_vide_ne_casse_rien():
    metrics.record("vide", {"timestamp": "2026-12-07T10:00:00.000Z", "numInputRows": 0, "sources": [{}], "sink": {"numOutputRows": -1}})
    assert value("streaming_output_rows_total", query="vide") == 0
