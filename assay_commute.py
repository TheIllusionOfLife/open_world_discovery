"""Transfer measurement choice to an unseen hour and a later calendar year."""

import csv
from collections import defaultdict
from datetime import date, timedelta
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import mean, pvariance
from typing import NamedTuple

from assay_advice import learn

HOURS = (7, 8, 12, 16)
GRID = (7, 8, 9, 12, 15, 16, 17, 18, 19)
FILE = Path(__file__).parent / "evidence/bike_hour.csv"


class Pair(NamedTuple):
    day: date
    work: int
    bits: dict


@cache
def days():
    if (
        sha256(FILE.read_bytes()).hexdigest()
        != "b03a2d02e8c10f435c43c7f0b358b7e34a003afea53dbc37f0183f2763295133"
    ):
        raise ValueError("unexpected record")
    data = defaultdict(dict)
    with FILE.open() as f:
        for row in csv.DictReader(f):
            d = date.fromisoformat(row["dteday"])
            h = int(row["hr"])
            if h in data[d]:
                raise ValueError("duplicate hour")
            data[d][h] = row
    return dict(data)


def pairs(year):
    data = days()
    kept = []
    excluded = 0
    for d in sorted(data):
        if d.year != year or (d.timetuple().tm_yday - 1) % 14 < 7:
            continue
        a, b = data[d], data.get(d - timedelta(days=7), {})
        if not set(GRID) <= a.keys() & b.keys():
            excluded += 1
            continue
        bits = {j: int(a[j]["cnt"]) >= int(b[j]["cnt"]) for j in GRID}
        kept.append(Pair(d, int(a[7]["workingday"]), bits))
    return kept, excluded


def split():
    early, _ = pairs(2011)
    held, _ = pairs(2012)
    if len(early) != 178 or len(held) != 180:
        raise ValueError("split changed")
    return early[:58], early[58:], held


def teach(peer):
    def accuracy(j, w):
        return mean(
            r.bits[HOURS[j]] == r.bits[t] for r in peer if r.work == w for t in (18, 19)
        )

    return tuple(max(range(4), key=lambda j: accuracy(j, w)) for w in (0, 1))


def schedule(flags, teacher, seed):
    rng = Random(seed)
    solo = [rng.randrange(4) for _ in range(2 * len(flags))]
    guided = solo.copy()
    slots = [2 * i + i % 2 for i in range(len(flags))]
    for i, s in enumerate(slots):
        guided[s] = teacher[flags[i]]
    replay = guided.copy()
    for s, u in zip(slots, rng.sample(slots, len(slots)), strict=True):
        replay[s] = guided[u]
    return dict(solo=solo, replay=replay, guided=guided)


def practice(rows, teacher, seed):
    plans = schedule([r.work for r in rows], teacher, seed)
    return {
        k: learn(
            [
                (r.work, a, r.bits[HOURS[a]] == r.bits[18 + i % 2])
                for i, a in enumerate(plan)
                for r in [rows[i // 2]]
            ]
        )[:2]
        for k, plan in plans.items()
    }


def accuracy(held, policy):
    return mean(r.bits[HOURS[policy[r.work]]] == r.bits[17] for r in held)


def exposure_controls():
    peer, train, held = split()
    by_var = tuple(
        max(
            range(4),
            key=lambda j: pvariance(
                int(days()[r.day][HOURS[j]]["cnt"]) for r in peer if r.work == w
            ),
        )
        for w in (0, 1)
    )
    values = {}
    scores = {(a, b): accuracy(held, (a, b)) for a in range(4) for b in range(4)}
    for name, rule in [
        ("off8", (1, 3)),
        ("work8", (3, 1)),
        ("variance", by_var),
    ]:
        runs = [
            practice(train[12 * b : 12 * b + 12], rule, f"commute/{b}/{j}")
            for b in range(10)
            for j in range(64)
        ]

        values[name] = dict(
            hours=[HOURS[j] for j in rule],
            guided=mean(scores[p["guided"]] for p in runs),
            replay=mean(scores[p["replay"]] for p in runs),
            copy=scores[rule],
        )
    return values


def run():
    peer, train, held = split()
    teacher = teach(peer)
    scores = {(a, b): accuracy(held, (a, b)) for a in range(4) for b in range(4)}
    morning = {p: mean(p[r.work] < 2 for r in held) for p in scores}
    batches = []
    for b in range(10):
        runs = [
            practice(train[b * 12 : b * 12 + 12], teacher, f"commute/{b}/{j}")
            for j in range(64)
        ]
        values = {k: mean(scores[p[k]] for p in runs) for k in runs[0]}
        values.update(
            swapped=mean(scores[p["guided"][::-1]] for p in runs),
            morning=mean(morning[p["guided"]] for p in runs),
        )
        batches.append(values)
    overall = {k: mean(v[k] for v in batches) for k in batches[0]}
    diffs = {
        k: [v["guided"] - v[k] for v in batches] for k in ("solo", "replay", "swapped")
    }
    fixed = [scores[a, a] for a in range(4)]
    ok = (
        overall["guided"] - max(overall["solo"], overall["replay"], fixed[-1]) >= 0.01
        and overall["guided"] > overall["swapped"]
        and overall["morning"] >= 0.25
    )
    return dict(
        outcome="positive" if ok else "negative",
        overall=overall,
        teacher_hours=[HOURS[a] for a in teacher],
        copy=scores[teacher],
        fixed=fixed,
        ceiling=max(scores.values()),
        paired_ranges={k: [min(v), max(v)] for k, v in diffs.items()},
        batches=batches,
        post_hoc=exposure_controls(),
        missing_by_reason=dict(
            incomplete_pairs=sum(pairs(year)[1] for year in (2011, 2012)),
            invalid_action=0,
        ),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
