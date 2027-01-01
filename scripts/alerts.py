"""Disposable local notification channel for the single-host recovery drill."""

import json
import time
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

SIGNALS = frozenset({"api", "model", "grafana", "prometheus", "scrape"})


def event(number: int, status: str, signals: tuple[str, ...]) -> bytes:
    return json.dumps(
        {"id": number, "status": status, "signals": signals}, sort_keys=True
    ).encode()


@contextmanager
def receiver():
    """Bind only to an ephemeral loopback port for one short rehearsal."""
    received: dict[int, bytes] = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.connection.settimeout(2)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if self.path != "/alerts" or not 0 < size <= 512:
                    raise ValueError
                body = self.rfile.read(size)
                data = json.loads(body)
                number, status, signals = data["id"], data["status"], data["signals"]
                if (
                    type(number) is not int
                    or not 1 <= number <= 128
                    or status not in ("firing", "resolved")
                    or not signals
                    or not set(signals) <= SIGNALS
                    or body != event(number, status, tuple(sorted(set(signals))))
                ):
                    raise ValueError
            except (TypeError, ValueError, KeyError, OSError):
                self.send_response(400)
            else:
                # Accept an identical replay after an ambiguous acknowledgement.
                self.send_response(
                    204 if received.setdefault(number, body) == body else 409
                )
            self.end_headers()

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            yield server.server_port, received
        finally:
            server.shutdown()
            thread.join()


def deliver(port: int, body: bytes) -> None:
    for attempt in range(3):
        connection = HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            connection.request(
                "POST", "/alerts", body, {"Content-Type": "application/json"}
            )
            status = connection.getresponse().status
            if status == 204:
                return
            if status != 429 and status < 500:
                raise RuntimeError(f"Alert rejected (HTTP {status})")
        except (OSError, HTTPException):
            pass
        finally:
            connection.close()
        if attempt < 2:
            time.sleep(0.1 * 2**attempt)
    raise RuntimeError("Alert delivery failed after three attempts")


class Notifications:
    """Group the current failed probes. One publisher per receiver lifetime."""

    def __init__(self, port: int):
        self.port = port
        self.sent = 0
        self.active: set[str] = set()
        self.pending: bytes | None = None

    def update(self, checks: dict[str, bool]) -> None:
        if checks.keys() != SIGNALS or any(
            type(v) is not bool for v in checks.values()
        ):
            raise ValueError("Incomplete watchdog snapshot")
        failed = {name for name, ok in checks.items() if not ok}
        if self.pending:
            self._flush()
        for status, changed in (
            ("firing", failed - self.active),
            ("resolved", self.active - failed),
        ):
            if changed:
                self.pending = event(self.sent + 1, status, tuple(sorted(changed)))
                self._flush()

    def _flush(self):
        assert self.pending is not None
        deliver(self.port, self.pending)
        data = json.loads(self.pending)
        if data["status"] == "firing":
            self.active.update(data["signals"])
        else:
            self.active.difference_update(data["signals"])
        self.sent += 1
        self.pending = None
        print(f"Local notification acknowledged {data}", flush=True)
