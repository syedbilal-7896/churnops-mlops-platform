"""Disposable local notification channel for the single-host recovery drill."""

import json
import sqlite3
import time
from collections.abc import Mapping
from contextlib import closing, contextmanager
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

SIGNALS = frozenset({"api", "model", "grafana", "prometheus", "scrape"})


def event(number: int, status: str, signals: tuple[str, ...]) -> bytes:
    return json.dumps(
        {"id": number, "status": status, "signals": signals}, sort_keys=True
    ).encode()


class Receipts(Mapping[int, bytes]):
    """Read committed acknowledgements without sharing the server connection."""

    def __init__(self, path: Path):
        self.path = path

    def _snapshot(self):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            return dict(db.execute("SELECT id, body FROM receipts ORDER BY id"))

    def __getitem__(self, key):
        return self._snapshot()[key]

    def __iter__(self):
        return iter(self._snapshot())

    def __len__(self):
        return len(self._snapshot())


def _serve(path, ready, stop):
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
                try:
                    with db:
                        db.execute(
                            "INSERT INTO receipts(id, body) VALUES (?, ?) ON CONFLICT(id) DO NOTHING",
                            (number, body),
                        )
                        saved = db.execute(
                            "SELECT body FROM receipts WHERE id = ?", (number,)
                        ).fetchone()
                except sqlite3.Error:
                    self.send_response(503)
                else:
                    # Acknowledge only after transaction commit, including identical retries.
                    self.send_response(204 if saved == (body,) else 409)
            self.end_headers()

    with closing(sqlite3.connect(path, timeout=0.5)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute(
            "CREATE TABLE IF NOT EXISTS receipts(id INTEGER PRIMARY KEY, body BLOB NOT NULL)"
        )
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.timeout = 0.1
            ready.send(server.server_port)
            while not stop.is_set():
                server.handle_request()


@contextmanager
def receiver(database: Path | None = None):
    """Run the receiver in a separate process. One database per publisher session."""
    context = get_context("spawn")
    with TemporaryDirectory() as tmp:
        path = (database or Path(tmp) / "receipts.sqlite").absolute()
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError("Use a regular local receipt file")
        path.touch(mode=0o600, exist_ok=True)
        reader, writer = context.Pipe(duplex=False)
        stop = context.Event()
        process = context.Process(target=_serve, args=(path, writer, stop), daemon=True)
        with reader, writer:
            process.start()
            writer.close()
            try:
                if not reader.poll(10):
                    raise RuntimeError("Receiver startup timed out")
                yield reader.recv(), Receipts(path)
            finally:
                stop.set()
                process.join(3)
                if process.is_alive():
                    process.terminate()
                    process.join(3)
            if process.exitcode != 0:
                raise RuntimeError("Receiver exited abnormally")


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
