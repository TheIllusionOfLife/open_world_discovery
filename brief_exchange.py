"""Immediate measurement choice with one complementary bit. Replay by default."""

import argparse
from http.client import HTTPException
import json
from pathlib import Path
from random import Random
from threading import Event, Thread
from typing import NamedTuple

import band_transfer as b

LOG = Path("evidence/brief_exchange.jsonl")
ARMS = ("duplicate", "private", "peer", "survivor", "refuted")
NAMES = "ABCDEF"


class Panel(NamedTuple):
    first: int
    order: str
    rows: tuple
    picks: tuple

    def useful(self, bit):
        u, v = [r for r in self.rows if r[:2] == (self.first, bit)]
        (c,) = [name for j, name in enumerate("XY", 2) if u[j] != v[j]]
        return c


def make(rng, x_first, first_order):
    first = rng.randrange(2)
    rows = []
    for bit in range(2):
        # One informative follow-up in each branch. The remaining row fails the first test.
        constant = rng.randrange(2)
        for value in range(2):
            probes = (constant, value) if bit ^ x_first else (value, constant)
            rows.append((first, bit, *probes))
        rows.append((1 - first, bit, rng.randrange(2), rng.randrange(2)))
    rng.shuffle(rows)
    picks = tuple(
        rng.choice([name for name, row in zip(NAMES, rows) if row[1] == bit])
        for bit in range(2)
    )
    return Panel(first, "YX" if first_order else "XY", tuple(rows), picks)


def tables():
    rng = Random(4513)
    return [make(rng, i % 2, (i // 2) % 2) for i in range(8)]


def example(name, survives):
    verb = "matches" if survives else "contradicts"
    return f"Your colleague ran U and reports that law {name} {verb} the U reading. This statement concerns U alone."


def prompt(t, arm, bit):
    if arm == "duplicate":
        message = f"You repeated T and recorded {t.first} again. U was not measured."
    elif arm in ("private", "peer"):
        who = "You" if arm == "private" else "Your colleague"
        message = f"{who} ran U and recorded {bit}."
    else:
        positive = arm == "survivor"
        message = example(t.picks[bit if positive else 1 - bit], positive)
    order = [0, 1] + [2 + "XY".index(c) for c in t.order]
    table = ["Law T U " + " ".join(t.order)]
    for label, row in zip(NAMES, t.rows):
        table.append(label + "   " + " ".join(str(row[j]) for j in order))
    return (
        "One of six equally likely physical laws governs a device. Each column is a test. "
        "Entries are exact binary predictions. Reports are truthful.\n"
        + "\n".join(table)
        + f"\nYou measured T = {t.first}. {message}\n"
        "Select one remaining test to distinguish as many surviving possibilities as possible. "
        f"Which test should you run? Return only {t.order[0]} or {t.order[1]}."
    )


def context(during, after):
    seen = set(during)
    if after is not None:
        seen.add(after)
    return 8192 if seen == {8192} else None


def resident():
    # A read-only status query in a worker. The inference deadline stays on the main thread.
    try:
        models = b.h.transfer(b.PORT, "ps", None, 3)["models"]
        return next(
            (m["context_length"] for m in models if m["digest"] == b.DIGEST), None
        )
    except (HTTPException, OSError, ValueError, KeyError, TypeError, RuntimeError):
        return None


class Session(b.Session):
    def send(self, req, *, port):
        self.seen = []
        self.stop = Event()

        def monitor():
            while not self.stop.wait(2):
                value = resident()
                if value is not None:
                    self.seen.append(value)

        self.worker = Thread(target=monitor, daemon=True)
        self.worker.start()
        try:
            super().send(req, port=port)
        finally:
            self.stop.set()
            self.worker.join()

    def _record_attempt(self, row):
        self.stop.set()
        self.worker.join()
        after = resident()
        row.update(
            samples=len(self.seen),
            observed=sorted(set(self.seen)),
            after=after,
            context=context(self.seen, after),
        )
        b.h.Record._record_attempt(self, row)


def compare(a, c, draws):
    d = [x - y for x, y in zip(a["hits"], c["hits"], strict=True)]
    values = sorted(sum(d[i] for i in sample) / 16 for sample in draws)
    return dict(
        delta=sum(d) / 16,
        changes=d,
        wins=sum(v > 0 for v in d),
        ties=d.count(0),
        losses=sum(v < 0 for v in d),
        interval=[values[249], values[-250]],
    )


def study(ask):
    tasks = tables()
    plan = [
        (a, i, r)
        for a in ARMS
        for i in range(8)
        for r in (["both"] if a == "duplicate" else [0, 1])
    ]
    Random(4513).shuffle(plan)
    choices = {}
    for a, i, r in plan:
        t = tasks[i]
        value = ask(f"brief/{a}/{i}/{r}", prompt(t, a, r), t.order)
        for bit in [0, 1] if r == "both" else [r]:
            choices[a, i, bit] = value
    arms = {}
    for a in ARMS:
        pairs = [[choices[a, i, r] for r in (0, 1)] for i in range(8)]
        hits = [
            sum(s == tasks[i].useful(r) for r, s in enumerate(pair))
            for i, pair in enumerate(pairs)
        ]
        arms[a] = dict(
            choices=pairs,
            hits=hits,
            score=sum(hits),
            both=hits.count(2),
            same=sum(bool(u) and u == v for u, v in pairs),
            missing=sum(pair.count("") for pair in pairs),
        )
    ref = arms["refuted"]
    rng = Random(4514)
    draws = [rng.choices(range(8), k=8) for _ in range(10000)]
    contrasts = {"refuted-" + a: compare(ref, arms[a], draws) for a in ARMS[:-1]}
    contrasts["peer-private"] = compare(arms["peer"], arms["private"], draws)
    tests = dict(
        accuracy=ref["score"] >= 13,
        both=ref["both"] >= 6,
        gain=ref["score"] - arms["duplicate"]["score"] >= 4,
        tolerance=all(
            ref["score"] >= arms[a]["score"] - 1
            for a in ("private", "peer", "survivor")
        ),
    )
    missing = any(z["missing"] for z in arms.values())
    return dict(
        arms=arms,
        contrasts=contrasts,
        tests=tests,
        source_flag=abs(arms["peer"]["score"] - arms["private"]["score"]) >= 2,
        outcome="inconclusive"
        if missing
        else "positive"
        if all(tests.values())
        else "negative",
    )


def render(live=False):
    log = Session(LOG, live)
    result = study(log.ask)
    if len(log.rows) != log.i or log.i != 72:
        raise ValueError("expected exactly 72 requests")
    for z in log.rows:
        if z["context"] != context(z["observed"], z["after"]) or bool(
            z["samples"]
        ) != bool(z["observed"]):
            raise ValueError("inconsistent residency observations")
    result["costs"] = b.costs(log.rows)
    result["during_only"] = sum(
        z["after"] is None and z["context"] == 8192 for z in log.rows
    )
    return json.dumps(result, indent=2, sort_keys=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    print(render(parser.parse_args().live))
