"""Immediate-accuracy choices on matched empirical panels. Only --live contacts Gemma."""

from collections import Counter
from functools import cache
from itertools import combinations
import json
import signal
from http.client import HTTPResponse
import os
from pathlib import Path
from statistics import median
import sys
import time

from after_worlds import bench, plans, score
from assay_advice import partition
from decision_lab import codes
from http.client import HTTPConnection, HTTPException, IncompleteRead
from muse_session import request, MODELS
import re
from stage3 import Board, ORDERS

ROOT = Path(__file__).parent
PROTOCOL = json.loads((ROOT / "research/guard/gemma-horizon/protocol.json").read_text())
LOG = ROOT / "evidence/gemma_horizon.jsonl"
SKIP = {"red": (0, 12, 132, 144, 204), "white": (132, 144, 180, 204, 228, 252, 276)}
ROLES = ("optimal", "lure", "foil")
ARMS = ("solo", "rule")
PLANS = plans()
PORT = 11434
VERSION = "0.22.1"


def panel(block):
    for fields in combinations(range(10), 3):
        features = [tuple(r[j] for j in fields) for r in block]
        for g in range(11):
            if g in fields:
                continue
            rows = [(x, r[g], 1) for x, r in zip(features, block, strict=True)]
            immediate = [round(12 * score(rows, (j, None, None))) for j in range(3)]
            if immediate.count(max(immediate)) != 1:
                continue
            lure = immediate.index(max(immediate))
            values = {t: round(12 * score(rows, t)) for t in PLANS}
            key = max(values, key=values.get)
            opt = key[0]
            if list(values.values()).count(values[key]) != 1 or immediate[opt] != min(
                immediate
            ):
                continue
            foil = 3 - opt - lure
            imbalance = [abs(sum(x[j] for x in features) - 6) for j in range(3)]
            best = [max(v for t, v in values.items() if t[0] == j) for j in range(3)]
            if best[lure] != best[foil] or imbalance[lure] != imbalance[foil]:
                continue
            m = bench(rows)
            if (
                m["adaptive"] - m["fixed"] < 0.05
                or m["adaptive"] - max(m["balance"], m["greedy"]) < 0.03
            ):
                continue
            return dict(
                fields=fields,
                goal=g,
                rows=rows,
                roles=(opt, lure, foil),
                key=key,
                immediate=immediate,
                best=best,
                imbalance=imbalance,
                bench=m,
            )


@cache
def select():
    panels = []
    for color, skip in SKIP.items():
        ref, source, _, _ = partition(color)
        cut = [median(r[j] for r in ref) for j in range(11)]
        n = 0
        for start in range(0, len(source) - 11, 12):
            if start in skip:
                continue
            block = [
                tuple(int(r[j] >= t) for j, t in enumerate(cut))
                for r in source[start : start + 12]
            ]
            if p := panel(block):
                panels.append(dict(color=color, start=start, **p))
                n += 1
                if n == 6:
                    break
        if n != 6:
            raise ValueError("insufficient panels")
    return panels


class View(Board):
    def prompt(self, note, first=None, bit=None):
        def name(j):
            return "LMN"[self.columns.index(j)]

        table = "\n".join(
            " ".join(str(x[j]) for j in self.columns) + f" {y}" for x, y, _ in self.rows
        )
        menu = ", ".join(
            f"{name(j)}={self.codes[j]}" for j in self.columns if j != first
        )
        task = "Choose the first test."
        if first is not None:
            task = f"First test {name(first)}, result {bit}. Choose a different second test."
        return f"""Private strategy: {note}
One row from this table of wine samples is drawn uniformly. Take two different binary tests. You may adapt the second test to the first result. Maximize expected target accuracy. The predictor uses the majority target among rows matching the test results. Each listed row counts once.
L M N target
{table}
{task} Options: {menu}. Return only the two-bit code of your choice."""


def display(p, i, v):
    # columns maps display position to source feature index, codes do the reverse.
    slots = ORDERS[i % 6]
    cols = tuple(p["roles"][slots.index((k - v) % 3)] for k in range(3))
    labels = (("00", "01", "10"), ("01", "10", "00"))[v]
    return View(
        p["rows"][:: 1 - 2 * v],
        cols,
        tuple(labels[cols.index(j)] for j in range(3)),
        cols,
    )


def evaluate(p, tree):
    if None in tree:
        return dict(tree=list(tree), valid=False, optimal=False)
    a, b, c = tree
    if tuple(tree) not in PLANS:
        raise ValueError("illegal plan")

    def count(bit, j):
        group = [(x[j], y) for x, y, _ in p["rows"] if x[a] == bit]
        return sum(max(group.count((z, y)) for y in (0, 1)) for z in (0, 1))

    reg = [max(p["best"]) - p["best"][a]]
    hits = 0
    for bit, j in enumerate([b, c]):
        part = count(bit, j)
        reg.append(max(count(bit, k) for k in range(3) if k != a) - part)
        hits += part
    return dict(
        tree=list(tree),
        role=ROLES[p["roles"].index(a)],
        valid=True,
        optimal=not any(reg),
        hits=hits,
        regret=reg,
        diagnosis=reg.index(max(reg)) if any(reg) else None,
    )


def decide(p, b, arm, ask):
    note = "No advice" if arm == "solo" else PROTOCOL["rule"]

    def choose(*args):
        return b.choose(lambda prompt, _: ask(prompt, arm), note, *args)

    first = choose()
    tree = [first]
    if first is not None:
        tree.extend(choose(first, k) for k in (0, 1))
    return evaluate(p, tree)


def summary(data):
    if len(data) != 12 or any(len(d[k]) != 2 for d in data for k in ARMS):
        raise ValueError("incomplete design")

    def stable(view):
        if not all(t["valid"] for t in view):
            return "invalid"
        return view[0]["role"] if view[0]["role"] == view[1]["role"] else "switched"

    def both(view, right):
        return all(t["valid"] and t["optimal"] == right for t in view)

    def stats(arm):
        pairs = [d[arm] for d in data]
        valid = [t for pair in pairs for t in pair if t["valid"]]
        return dict(
            stable={
                r: sum(stable(v) == r for v in pairs)
                for r in (*ROLES, "switched", "invalid")
            },
            valid=len(valid),
            optimal=sum(t["optimal"] for t in valid),
            both_optimal=sum(both(v, True) for v in pairs),
            both_wrong=sum(both(v, False) for v in pairs),
            hits=sum(t["hits"] for t in valid),
            denominator=12 * len(valid),
            errors=[sum(t["regret"][j] > 0 for t in valid) for j in range(3)],
            repeated=[
                sum(
                    both(v, False) and all(t["diagnosis"] == j for t in v)
                    for v in pairs
                )
                for j in range(3)
            ],
        )

    pairs = [
        (s, r)
        for row in data
        for s, r in zip(row["solo"], row["rule"], strict=True)
        if s["valid"] and r["valid"]
    ]
    gains = [r["hits"] - s["hits"] for s, r in pairs]
    if len(gains) != 24:
        return dict(
            signature=None,
            development=False,
            valid_pairs=len(gains),
            paired_pp=100 * sum(gains) / (12 * len(gains)) if gains else None,
        )
    arms = {a: stats(a) for a in ARMS}
    solo, rule = arms.values()
    fix = [
        i
        for i, d in enumerate(data)
        if both(d["solo"], False) and both(d["rule"], True)
    ]
    harm = [
        i
        for i, d in enumerate(data)
        if both(d["solo"], True) and both(d["rule"], False)
    ]
    locations = sorted({data[i]["solo"][0]["diagnosis"] for i in fix})
    excess = solo["stable"]["lure"] - solo["stable"]["foil"]
    reduction = solo["stable"]["lure"] - rule["stable"]["lure"]
    return dict(
        signature=(excess >= 4 and reduction >= 4 and 100 * sum(gains) >= 2 * 288),
        development=rule["both_optimal"] >= 11
        and len(fix) >= 4
        and len(locations) >= 2,
        valid_pairs=len(gains),
        excess=excess,
        reduction=reduction,
        delta_hits=sum(gains),
        paired_pp=100 * sum(gains) / (12 * len(gains)) if gains else None,
        improved=sum(x > 0 for x in gains),
        worse=sum(x < 0 for x in gains),
        tied=gains.count(0),
        fixes=fix,
        harms=harm,
        locations=locations,
        **arms,
        transitions=Counter(stable(d["solo"]) + "->" + stable(d["rule"]) for d in data),
        by_color={
            color: {arm: [stable(d[arm]) for d in data[i : i + 6]] for arm in ARMS}
            for color, i in (("red", 0), ("white", 6))
        },
    )


class StatusError(RuntimeError):
    def __init__(self, status, payload, *, incomplete=False):
        self.incomplete = incomplete
        super().__init__(f"HTTP {status}")
        self.status, self.payload = status, payload


def valid_count(x):
    return type(x) is int and x >= 0


def usage(payload):
    try:
        data = json.loads(payload)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        dest: data[k]
        for dest, k in (("tokens", "eval_count"), ("inputs", "prompt_eval_count"))
        if valid_count(data.get(k))
    }


class HeaderReader:
    def __init__(self, fp):
        self.fp = fp
        self.complete = False

    def readline(self, *args):
        line = self.fp.readline(*args)
        self.complete = line == b"\r\n"
        return line

    def close(self):
        self.fp.close()


class CheckedResponse(HTTPResponse):
    """Only an unambiguous, complete zero length response can permit a retry."""

    verified_empty = False

    def begin(self):
        if self.headers is not None:
            return
        reader = HeaderReader(self.fp)
        self.fp = reader
        try:
            super().begin()
        finally:
            self.fp = reader.fp
        lengths = self.headers.get_all("Content-Length", [])
        transfers = self.headers.get_all("Transfer-Encoding", [])
        sized = (
            len(lengths) == 1
            and re.fullmatch("[0-9]+", lengths[0]) is not None
            and self.length is not None
            and not transfers
        )
        chunked = not lengths and self.chunked and len(transfers) == 1
        self.framed = bool(
            reader.complete and not self.headers.defects and (sized or chunked)
        )
        self.verified_empty = self.framed and lengths == ["0"]

    def _get_chunk_left(self):
        # Strict subset used by local Ollama. read1 calls this before every
        # payload read. CPython otherwise ignores a missing trailer terminator.
        if self.chunk_left:
            return self.chunk_left
        if self.chunk_left == 0 and self.fp.read(2) != b"\r\n":
            raise IncompleteRead(b"")
        line = self.fp.readline(4096)
        if not re.fullmatch(rb"[a-fA-F0-9]{1,16}\r\n", line):
            raise IncompleteRead(b"")
        self.chunk_left = int(line, 16)
        if self.chunk_left:
            return self.chunk_left
        if self.fp.readline(4096) != b"\r\n":
            raise IncompleteRead(b"")
        self.chunk_left = None
        self._close_conn()
        return None


def api(port, path, body=None, limit=30):
    # Live collection runs in a dedicated main-thread POSIX CLI. A per-read
    # timeout alone cannot terminate a stream of individually fast fragments.
    def expire(*_):
        raise TimeoutError("request deadline")

    if signal.getitimer(signal.ITIMER_REAL) != (0.0, 0.0):
        raise RuntimeError("real-time timer already active")
    previous = signal.signal(signal.SIGALRM, expire)
    try:
        signal.setitimer(signal.ITIMER_REAL, limit)
        return transfer(port, path, body, limit)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def transfer(port, path, body, limit):
    conn = HTTPConnection("127.0.0.1", port, timeout=limit)
    conn.response_class = CheckedResponse
    try:
        conn.request(
            "GET" if body is None else "POST",
            "/api/" + path,
            json.dumps(body) if body is not None else None,
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        # read1 delivers payload bytes before the next chunk boundary or network
        # read can fail. A missing CRLF belongs to framing, never the payload.
        received = bytearray()
        try:
            while block := response.read1(65536):
                received.extend(block)
        except (HTTPException, OSError) as exc:
            if isinstance(exc, IncompleteRead) and not response.chunked:
                received.extend(exc.partial)
            raise StatusError(
                response.status, bytes(received), incomplete=True
            ) from exc
        data = bytes(received)
        if (
            getattr(response, "framed", True) is False
            or response.length
            or (
                response.status == 500
                and not data
                and getattr(response, "verified_empty", False) is not True
            )
        ):
            raise StatusError(response.status, data, incomplete=True)
        if response.status != 200:
            raise StatusError(response.status, data)
        try:
            value = json.loads(data)
            if path == "chat":
                if (
                    not isinstance(value, dict)
                    or not isinstance(value.get("message"), dict)
                    or not isinstance(value["message"].get("content"), str)
                    or not isinstance(value.get("done_reason"), str)
                    or value.get("done", True) is not True
                    or "error" in value
                    or any(
                        not valid_count(value.get(k))
                        for k in ("eval_count", "prompt_eval_count")
                        if k in value
                    )
                ):
                    raise ValueError("malformed response")
        except (ValueError, RecursionError) as exc:
            raise StatusError(response.status, data) from exc
        return value
    finally:
        conn.close()


def check_model():
    tag, digest, _ = MODELS["gemma"]
    if api(PORT, "version")["version"] != VERSION or not any(
        m["name"] == tag and m["digest"] == digest and not m.get("remote_host")
        for m in api(PORT, "tags")["models"]
    ):
        raise RuntimeError("Gemma pin mismatch")


class Record:
    def __init__(self, path, live):
        self.path, self.live = path, live
        self.marker = path.with_name(path.name + ".pending")
        if live and self.marker.exists():
            raise RuntimeError("unresolved inference attempt")
        self.prefix = path.read_bytes() if path.exists() else b""
        if live and self.prefix and not self.prefix.endswith(b"\n"):
            raise ValueError("unterminated JSONL entry")
        self.rows = [json.loads(s) for s in self.prefix.splitlines()]
        self.i = 0
        self.totals = {
            a: Counter(
                {
                    k: 0
                    for k in (
                        "decisions",
                        "attempts",
                        "http_500",
                        "timeout",
                        "length",
                        "blank",
                        "format",
                        "illegal",
                        "other",
                        "tokens",
                        "inputs",
                        "seconds",
                        "ok",
                    )
                }
            )
            for a in ARMS
        }

    def _chat(self, port, body):
        return api(port, "chat", body, 900)

    def send(self, req, *, port=None):
        # A crash at any point leaves evidence and disables automatic resubmission.
        with self.marker.open("x") as f:
            if (self.path.read_bytes() if self.path.exists() else b"") != self.prefix:
                self.marker.unlink()
                raise RuntimeError("log changed during collection")
            print(json.dumps(dict(index=self.i, request=req)), file=f)
            f.flush()
            os.fsync(f.fileno())
        start = time.monotonic()
        try:
            z = self._chat(PORT if port is None else port, req["body"])
            info = dict(
                raw=z["message"]["content"],
                reason=z["done_reason"],
                tokens=z.get("eval_count"),
                inputs=z.get("prompt_eval_count"),
            )
            if not all(isinstance(info[k], str) for k in ("raw", "reason")) or any(
                info[k] is not None and type(info[k]) is not int
                for k in ("tokens", "inputs")
            ):
                raise ValueError("malformed completion")
        except StatusError as exc:
            info = dict(
                raw=exc.payload.decode("utf-8", errors="surrogateescape"),
                http_status=exc.status,
                reason="timeout"
                if isinstance(exc.__cause__, TimeoutError)
                else "incomplete"
                if exc.incomplete
                else "malformed"
                if exc.status == 200
                else f"http_{exc.status}",
                **usage(exc.payload),
            )
        except TimeoutError:
            info = dict(raw="", reason="timeout")
        except (
            HTTPException,
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
        ) as exc:
            info = dict(raw="", reason="failed", error=type(exc).__name__)
        row = dict(request=req, elapsed=round(time.monotonic() - start, 4), **info)
        self._record_attempt(row)

    def _record_attempt(self, row):
        line = (json.dumps(row) + "\n").encode()
        with self.path.open("ab") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        self.prefix += line
        self.marker.unlink()
        self.rows.append(row)
        print(
            self.i,
            row["request"]["arm"],
            row["reason"],
            row["elapsed"],
            file=sys.stderr,
            flush=True,
        )

    def ask(self, prompt, arm):
        menu = sorted(re.findall(r"[LMN]=([01]{2})", prompt.splitlines()[-1]))
        body = request("gemma", prompt, 32, menu or codes(2), think=False)
        req = dict(
            arm=arm, body=body, runtime=VERSION, digest=MODELS["gemma"][1], limit=900
        )
        total = self.totals[arm]
        total["decisions"] += 1
        for attempt in range(3):
            if self.i == len(self.rows):
                if not self.live:
                    raise ValueError("missing request")
                if attempt:
                    time.sleep(45)
                self.send(req)
            r = self.rows[self.i]
            if r["request"] != req:
                raise ValueError(f"changed request {self.i}")
            self.i += 1
            total["attempts"] += 1
            for k in ("tokens", "inputs"):
                total[k] += r.get(k) or 0
            total["seconds"] += r["elapsed"]
            if r.get("http_status") != 500:
                break
            total["http_500"] += 1
            if r["reason"] != "http_500" or r["raw"] or r["elapsed"] >= 900:
                break
        raw = r["raw"].strip()
        if raw.startswith('"') and raw.endswith('"'):
            raw = raw[1:-1]
        if r["reason"] == "timeout" or r["elapsed"] >= 900:
            state = "timeout"
        elif r["reason"] != "stop":
            state = "length" if r["reason"] == "length" else "other"
        elif not raw:
            state = "blank"
        elif raw not in codes(2):
            state = "format"
        elif (
            " Options: " in prompt
            and f"={raw}" not in prompt.rsplit(" Options: ", 1)[1]
        ):
            state = "illegal"
        else:
            state = "ok"
        total[state] += 1
        return raw if state == "ok" else ""


def design():
    panels = select()
    out = []
    for i, p in enumerate(panels):
        boards = [display(p, i, v) for v in range(2)]
        out.append(
            dict(
                **p,
                space=[evaluate(p, t) for t in PLANS],
                views=[dict(columns=b.columns, codes=b.codes) for b in boards],
            )
        )
    return out


def baselines():
    """Follow a fixed ranking, taking the highest remaining test on both branches."""
    from itertools import permutations

    result = {}
    for by in ("position", "code"):
        rows = []
        for order in permutations(range(3)):
            hits = stable = 0
            for i, p in enumerate(select()):
                starts = []
                for v in (0, 1):
                    b = display(p, i, v)
                    ranked = [
                        b.columns[j]
                        if by == "position"
                        else b.codes.index(format(j, "02b"))
                        for j in order
                    ]
                    a, f = ranked[:2]
                    starts.append(a)
                    hits += evaluate(p, (a, f, f))["hits"]
                stable += starts[0] == starts[1]
            rows.append(dict(priority=order, hits=hits, stable=stable))
        result[by] = rows
    return result


def collect(live=False):
    if live:
        check_model()
    log = Record(LOG, live)
    data = []
    for i, p in enumerate(select()):
        pair = {k: [] for k in ARMS}
        for v in (0, 1):
            b = display(p, i, v)
            for k in ARMS[:: (-1) ** (i + v)]:
                pair[k].append(decide(p, b, k, log.ask))
        data.append(pair)
    if log.i != len(log.rows):
        raise ValueError("unused requests")
    for totals in log.totals.values():
        totals["seconds"] = round(totals["seconds"], 4)
    return dict(
        result=summary(data),
        quality=log.totals,
        choices=data,
        panels=design(),
        baselines=baselines(),
    )


def render(live=False):
    return json.dumps(collect(live), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
