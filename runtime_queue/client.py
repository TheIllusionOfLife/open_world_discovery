"""Local Ollama admission. Keep one HTTP/1.1 connection until context verification."""

from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException, IncompleteRead
import json
import signal
import time


@contextmanager
def deadline(seconds, phase="inference"):
    # These local CLIs send from the main thread. Bound the whole exchange,
    # including a stalled or trickling response, not just individual reads.
    if signal.getitimer(signal.ITIMER_REAL) != (0.0, 0.0):
        raise RuntimeError("another alarm is in use")

    def expired(*_):
        raise TimeoutError(f"{phase} deadline")

    previous = signal.signal(signal.SIGALRM, expired)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


class Slot:
    def __init__(self, conn, wait_ns, admission_ns):
        self.conn = conn
        self.timing = dict(
            queue_ns=wait_ns,
            admission_ns=admission_ns,
            service_ns=None,
            total_ns=None,
            load_ns=None,
            prompt_ns=None,
            generation_ns=None,
            compute_ns=None,
        )
        self.counts = {}
        self.used = False

    def call(self, route, body, limit=900):
        if self.used or route not in ("chat", "generate") or self.conn.sock is None:
            raise RuntimeError("a fresh inference reservation is required")
        self.used = True
        self.conn.sock.settimeout(limit)
        start = time.monotonic_ns()
        try:
            with deadline(limit):
                self.conn.request(
                    "POST",
                    "/api/" + route,
                    json.dumps(body),
                    {"Content-Type": "application/json", "X-Research-Reserved": "1"},
                )
                response = self.conn.getresponse()
                data = self._receive(response)
                if (
                    response.status != 200
                    or response.getheader("X-Research-Wait-Ns")
                    != str(self.timing["queue_ns"])
                    or not getattr(response, "framed", True)
                    or response.length
                    or data.get("done") is not True
                    or "error" in data
                ):
                    raise HTTPException(f"invalid Ollama reply, HTTP {response.status}")
                return data
        finally:
            self.timing["service_ns"] = time.monotonic_ns() - start

    def _receive(self, response):
        raw = bytearray()
        try:
            while block := response.read1(65536):
                raw.extend(block)
        except IncompleteRead as exc:
            # A complete JSON value can still be followed by broken HTTP framing.
            if not response.chunked:
                raw.extend(exc.partial)
            raise
        finally:
            data = self._account(raw)
        return data

    def _account(self, raw):
        # Charge reported usage even when this attempt will be rejected.
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):
            return {}
        if not isinstance(data, dict):
            return {}
        for key in ("prompt_eval_count", "eval_count"):
            value = data.get(key)
            if type(value) is int and value >= 0:
                self.counts[key] = value
        for field, key in (
            ("load_duration", "load_ns"),
            ("total_duration", "total_ns"),
            ("prompt_eval_duration", "prompt_ns"),
            ("eval_duration", "generation_ns"),
        ):
            value = data.get(field)
            if type(value) is int and value >= 0:
                self.timing[key] = value
        a, b = self.timing["prompt_ns"], self.timing["generation_ns"]
        if a is not None and b is not None:
            self.timing["compute_ns"] = a + b
        return data


@contextmanager
def reserve(wait_limit=3600):
    start = time.monotonic_ns()
    conn = HTTPConnection("127.0.0.1", 11434, timeout=wait_limit)
    try:
        with deadline(wait_limit, "admission"):
            conn.request("POST", "/_research/slot", b"", {"X-Research-Slot": "1"})
            reply = conn.getresponse()
            reply.read()
            wait = reply.getheader("X-Research-Wait-Ns")
            if (
                reply.status != 204
                or conn.sock is None
                or not wait
                or not wait.isdecimal()
            ):
                raise HTTPException("Ollama admission unavailable")
            wait_ns = int(wait)
        admission_ns = time.monotonic_ns() - start
        if admission_ns >= wait_limit * 1e9:
            raise TimeoutError("admission deadline")
        yield Slot(conn, wait_ns, admission_ns)
    finally:
        conn.close()
