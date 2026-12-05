import httpx
import pytest

from app.core.resilience import CircuitBreaker, DependencyUnavailable, ResilientClient


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make_client(handler, clock=None, **options):
    breaker = CircuitBreaker("test", failure_threshold=2, reset_after=10, clock=clock or Clock())
    return ResilientClient(
        "test", "http://test", breaker=breaker, transport=httpx.MockTransport(handler),
        sleep=lambda seconds: None, **options,
    )


def test_retry_puis_succes():
    answers = [503, 503, 200]
    client = make_client(lambda request: httpx.Response(answers.pop(0)))
    assert client.request("GET", "/").status_code == 200
    assert answers == []


def test_timeout_reessaye_trois_fois():
    calls = []

    def handler(request):
        calls.append(1)
        raise httpx.ReadTimeout("trop long", request=request)

    with pytest.raises(DependencyUnavailable) as error:
        make_client(handler).request("GET", "/")
    assert error.value.reason == "ReadTimeout"
    assert len(calls) == 3


def test_une_erreur_4xx_n_est_pas_reessayee():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(409)

    client = make_client(handler)
    assert client.request("GET", "/").status_code == 409
    assert len(calls) == 1
    assert client.breaker.state == "closed"


def test_le_circuit_s_ouvre_puis_se_referme():
    calls = []
    status = {"code": 500}
    clock = Clock()

    def handler(request):
        calls.append(1)
        return httpx.Response(status["code"])

    client = make_client(handler, clock=clock, attempts=1)
    for _ in range(2):
        with pytest.raises(DependencyUnavailable):
            client.request("GET", "/")
    assert client.breaker.state == "open"

    with pytest.raises(DependencyUnavailable) as error:
        client.request("GET", "/")
    assert error.value.reason == "CIRCUIT_OPEN"
    assert len(calls) == 2

    clock.now = 11
    status["code"] = 200
    assert client.request("GET", "/").status_code == 200
    assert client.breaker.state == "closed"


def test_bulkhead_plein():
    client = make_client(lambda request: httpx.Response(200), max_concurrent=1)
    client.slots.acquire()
    with pytest.raises(DependencyUnavailable) as error:
        client.request("GET", "/")
    assert error.value.reason == "BULKHEAD_FULL"
