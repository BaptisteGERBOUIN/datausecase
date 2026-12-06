import logging
import threading
import time

import httpx

logger = logging.getLogger("resilience")


class DependencyUnavailable(Exception):
    def __init__(self, dependency: str, reason: str):
        super().__init__(f"{dependency} : {reason}")
        self.dependency = dependency
        self.reason = reason


class CircuitBreaker:
    def __init__(self, name: str, failure_threshold: int = 3, reset_after: float = 15.0, clock=time.monotonic):
        self.name = name
        self.failure_threshold = failure_threshold
        self.reset_after = reset_after
        self.clock = clock
        self.state = "closed"
        self.failures = 0
        self.opened_at = 0.0
        self.lock = threading.Lock()

    def allow(self) -> bool:
        with self.lock:
            if self.state == "closed":
                return True
            if self.state == "open" and self.clock() - self.opened_at >= self.reset_after:
                self._change("half_open")
                return True
            return False

    def record_success(self) -> None:
        with self.lock:
            self.failures = 0
            if self.state != "closed":
                self._change("closed")

    def record_failure(self) -> None:
        with self.lock:
            self.failures += 1
            if self.state == "half_open" or self.failures >= self.failure_threshold:
                self.opened_at = self.clock()
                if self.state != "open":
                    self._change("open")

    def _change(self, state: str) -> None:
        logger.warning("circuit %s : %s -> %s", self.name, self.state, state)
        self.state = state


class ResilientClient:
    def __init__(
        self,
        name: str,
        base_url: str,
        timeout: float = 2.0,
        attempts: int = 3,
        backoff: float = 0.2,
        max_concurrent: int = 10,
        breaker: CircuitBreaker | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep=time.sleep,
        headers: dict | None = None,
    ):
        self.name = name
        self.attempts = attempts
        self.backoff = backoff
        self.sleep = sleep
        self.breaker = breaker or CircuitBreaker(name)
        self.slots = threading.BoundedSemaphore(max_concurrent)
        self.http = httpx.Client(base_url=base_url, timeout=timeout, transport=transport, headers=headers)

    def request(self, method: str, path: str, **kwargs) -> httpx.Response:
        if not self.slots.acquire(blocking=False):
            raise DependencyUnavailable(self.name, "BULKHEAD_FULL")
        try:
            if not self.breaker.allow():
                raise DependencyUnavailable(self.name, "CIRCUIT_OPEN")
            return self._request_with_retry(method, path, **kwargs)
        finally:
            self.slots.release()

    def _request_with_retry(self, method: str, path: str, **kwargs) -> httpx.Response:
        succeeded = False
        error = "UNKNOWN"
        try:
            for attempt in range(1, self.attempts + 1):
                try:
                    response = self.http.request(method, path, **kwargs)
                    if response.status_code < 500:
                        succeeded = True
                        return response
                    error = f"HTTP {response.status_code}"
                except httpx.HTTPError as exc:
                    error = type(exc).__name__
                logger.warning("%s %s %s : essai %s/%s en échec (%s)",
                               self.name, method, path, attempt, self.attempts, error)
                if attempt < self.attempts:
                    self.sleep(self.backoff * 2 ** (attempt - 1))
            raise DependencyUnavailable(self.name, error)
        finally:
            if succeeded:
                self.breaker.record_success()
            else:
                self.breaker.record_failure()
