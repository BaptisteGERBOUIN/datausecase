import json
from datetime import datetime, timezone

from app.services.stream_state import StreamState

NOW = datetime(2026, 12, 7, 10, 30, tzinfo=timezone.utc)


def window(start, created=1, paid=1, revenue=1000):
    return json.dumps({"window_start": start, "window_end": start, "created": created, "paid": paid,
                       "cancelled": 0, "revenue_cents": revenue}).encode()


def alert(alert_id, kind, start, value=1):
    return json.dumps({"alert_id": alert_id, "type": kind, "severity": "high", "entity": "product:1", "message": "m",
                       "value": value, "window_start": start, "window_end": start}).encode()


def test_seules_les_fenetres_a_la_minute_pile_sont_additionnees():
    state = StreamState()
    state.apply("metrics.orders", window("2026-12-07T10:00:00.000Z", created=4, paid=2, revenue=3000))
    state.apply("metrics.orders", window("2026-12-07T10:00:10.000Z", created=9))
    state.apply("metrics.orders", window("2026-12-07T10:01:00.000Z", created=1, paid=1, revenue=600))
    today, hours = state.today(NOW)
    assert today == {"orders": 5, "paid": 3, "cancelled": 0, "revenue_cents": 3600, "average_basket_cents": 1200}
    assert hours[11] == {"hour": 11, "orders": 5}


def test_une_fenetre_recalculee_remplace_la_precedente():
    state = StreamState()
    state.apply("metrics.orders", window("2026-12-07T10:00:00.000Z", created=1))
    state.apply("metrics.orders", window("2026-12-07T10:00:00.000Z", created=3))
    assert state.today(NOW)[0]["orders"] == 3


def test_le_jour_suit_l_heure_de_paris():
    state = StreamState()
    state.apply("metrics.orders", window("2026-12-06T23:30:00.000Z", created=2))
    state.apply("metrics.orders", window("2026-12-06T22:30:00.000Z", created=7))
    assert state.today(NOW)[0]["orders"] == 2


def test_aucune_commande():
    today, hours = StreamState().today(NOW)
    assert today["average_basket_cents"] == 0
    assert len(hours) == 12


def test_une_alerte_reemise_n_apparait_qu_une_fois():
    state = StreamState()
    state.apply("alerts", alert("a", "stock_low", "2026-12-07T10:00:00.000Z", value=3))
    state.apply("alerts", alert("a", "stock_low", "2026-12-07T10:00:00.000Z", value=1))
    assert [item["value"] for item in state.latest_alerts()] == [1]


def test_un_type_bavard_ne_cache_pas_les_autres():
    state = StreamState()
    for index in range(20):
        state.apply("alerts", alert(f"p{index}", "payment_failed", f"2026-12-07T10:{index:02d}:00.000Z"))
    state.apply("alerts", alert("s", "stock_low", "2026-12-07T09:00:00.000Z"))
    types = [item["type"] for item in state.latest_alerts()]
    assert types.count("payment_failed") == 5
    assert types.count("stock_low") == 1


def test_un_message_illisible_est_ignore():
    state = StreamState()
    state.apply("alerts", b"pas du json")
    state.apply("metrics.orders", b"{}")
    assert state.latest_alerts() == []


def test_les_anciennes_donnees_sont_oubliees():
    state = StreamState()
    state.apply("metrics.orders", window("2026-12-01T10:00:00.000Z"))
    state.apply("alerts", alert("a", "stock_low", "2026-12-01T10:00:00.000Z"))
    state.prune(NOW)
    assert state.windows == {} and state.alerts == {}
