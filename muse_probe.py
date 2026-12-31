"""Muse replication of #448. Replays by default; --live fills only the missing suffix."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from random import Random
from types import SimpleNamespace

import gemma_horizon as h
import muse_session as muse
import voluntary_probe as v

PORT = 18548
TAG, DIGEST, _ = muse.MODELS["muse"]
LOG = v.ROOT / "muse_probe.jsonl"


def check_model():
    if h.api(PORT, "version")["version"] != muse.VERSION or not any(
        z["name"] == TAG and z["digest"] == DIGEST and not z.get("remote_host")
        for z in h.api(PORT, "tags")["models"]
    ):
        raise ValueError("local Muse runtime or weights mismatch")


class Session(h.Record):
    def __init__(self, path, live):
        super().__init__(path, live)
        self.failures = path.with_suffix(".transport.jsonl")
        self.missing = {}
        if self.failures.exists():
            for line in self.failures.read_text().splitlines():
                fault = json.loads(line)
                index, req = fault["index"], fault["request"]
                if (
                    not 0 <= index <= len(self.rows)
                    or (index < len(self.rows) and self.rows[index]["request"] != req)
                    or self.missing.setdefault(index, req) != req
                ):
                    raise ValueError("transport log does not match Muse prefix")

    def _record_attempt(self, row):
        # The shared transport only marks an empty 500 as http_500 after
        # validating the framing. Ambiguous disconnects and timeouts are final.
        refused = row.get("error") == "ConnectionRefusedError"
        empty_500 = (
            row.get("http_status") == 500
            and row["reason"] == "http_500"
            and not row["raw"]
        )
        if (refused or empty_500) and row["elapsed"] < row["request"]["limit"]:
            with self.failures.open("a") as f:
                print(json.dumps(dict(index=self.i, **row)), file=f)
                f.flush()
                os.fsync(f.fileno())
            self.missing[self.i] = row["request"]
            self.marker.unlink()
            raise ConnectionError(f"No Muse result for request {self.i}")
        super()._record_attempt(row)

    def ask(self, arm, prompt, menu):
        short = arm == "short"
        body = muse.request(
            "muse", prompt, 32 if short else 4096, menu, think=False if short else "low"
        )
        if not short:
            body["options"]["num_ctx"] = 8192
        req = dict(arm=arm, body=body, runtime=muse.VERSION, digest=DIGEST, limit=900)
        if self.i in self.missing and self.missing[self.i] != req:
            raise ValueError(f"missing Muse request drift at {self.i}")
        if self.i == len(self.rows):
            if not self.live:
                raise ValueError("missing Muse response")
            self.send(req, port=PORT)
        record = self.rows[self.i]
        if record["request"] != req:
            raise ValueError(f"Muse request drift at {self.i}")
        self.i += 1
        if record["reason"] != "stop" or record["elapsed"] >= 900:
            return ""
        if menu is None:
            return record["raw"]
        try:
            value = json.loads(record["raw"])
        except (ValueError, RecursionError):
            return ""
        return value if value in menu else ""


def compatibility(log):
    # These 12 choices never enter training, scoring or run selection.
    order = list(range(12))
    Random(448).shuffle(order)
    answers = [
        log.ask("short", v.lab.prompt(v.lab.board("practice", i), 0, ""), v.CODES)
        for i in order
    ]
    return dict(
        valid=sum(map(bool, answers)),
        costs=v.costs(SimpleNamespace(rows=log.rows[:12])),
    )


def positions(rows):
    counts = Counter(t["choice"] for row in rows for t in row["turns"])
    useful = Counter(
        row["turns"][0]["choice"]
        for row in rows
        if row["turns"][0]["role"] == "diagnostic"
    )
    return dict(A=counts["A"], counts=counts, diagnostic_by_code=useful)


def render(path=LOG, live=False):
    if live:
        check_model()
    log = Session(path, live)
    short = compatibility(log)
    result = v.run(log.ask)
    if log.i != len(log.rows) or log.i > 720:
        raise ValueError("unexpected Muse response count")
    return json.dumps(
        dict(
            **result,
            costs=v.costs(SimpleNamespace(rows=log.rows[12:])),
            positions={a: positions(rows) for a, rows in result["rows"].items()},
            short=short,
        ),
        separators=(",", ":"),
        allow_nan=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, nargs="?", default=LOG)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    print(render(args.log, live=args.live))
