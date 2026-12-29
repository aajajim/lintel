"""What the monitor reads: requests by result, how long they took, and health.

Requests carry the version that answered them, so that a release being tried is
not judged on what another one did.
"""

from __future__ import annotations

from collections.abc import Callable

from prometheus_client import Counter, Gauge, Histogram, start_http_server

requests = Counter(
    "http_requests", "Requests answered, health checks aside", ["version", "method", "status"]
)
seconds = Histogram(
    "http_request_seconds", "Time to answer a request, health checks aside", ["version"]
)
healthy = Gauge("service_healthy", "1 when the service and its database answer, 0 otherwise")


def record(version: str, method: str, status: int, duration: float) -> None:
    """Count one request.

    Args:
        version: The version that answered it.
        method: Its HTTP method.
        status: The status it was answered with.
        duration: How long the answer took, in seconds.
    """
    requests.labels(version, method, str(status)).inc()
    seconds.labels(version).observe(duration)


def watch_health(ping: Callable[[], None]) -> None:
    """Have the monitor's every reading try the service's database.

    Args:
        ping: Raises when the database does not answer.
    """

    def answer() -> float:
        try:
            ping()
        except Exception:  # noqa: BLE001 - whatever the reason, it is not healthy
            return 0
        return 1

    healthy.set_function(answer)


def serve(port: int) -> None:
    """Let the monitor read the figures, on a port of their own.

    They need no token, so the port must not be published outside the machine.

    Args:
        port: The port to listen on.
    """
    start_http_server(port)
