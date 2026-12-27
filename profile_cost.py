"""Where should a fixed initial monitoring budget be spent?"""

from pathlib import Path
import json
import sys
from plant_cases import ROOT
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from math import log1p
from random import Random
from statistics import fmean
from zipfile import ZipFile
import sparse_visits as s
import load_contrast as lc


def extract(path, dev=False):
    if sha256(path.read_bytes()).hexdigest() != lc.SHA:
        raise ValueError("bad archive")
    dates = {
        str(base + timedelta(days=i)): n == 4
        for n, base in [(4, date(2014, 1, 6)), (12, date(2014, 7, 7))]
        for i in range(7 * n)
        if i % 7 in (0, 3)
    }
    rows = defaultdict(list)
    with ZipFile(path) as z, z.open("LD2011_2014.txt") as f:
        next(f)
        for line in f:
            day = line[1:11].decode()
            if day > max(dates):
                break
            if day not in dates or line[15:20] != b"15:00":
                continue
            h = int(line[12:14])
            if not dates[day] and h % 2 == 0 and h not in [4, 18]:
                continue
            fields = line.strip().replace(b",", b".").split(b";")
            for i in range(1, 371):
                if (i % 10 <= 2 or not dev) and (dates[day] or i % 10 >= 2):
                    rows[i, day].append(round(log1p(float(fields[i])), 8))
    for (i, d), v in sorted(rows.items()):
        assert len(v) == (24 if dates[d] else 14)
        yield ",".join(map(str, [i, d, *v]))


def assignments(clients, n):
    return [[clients[(a * n + j) % len(clients)] for j in range(n)] for a in range(4)]


def prepare(data, dev, wd):
    prior = defaultdict(dict)
    test = defaultdict(dict)
    for (i, day), r in data.items():
        if date.fromisoformat(day).weekday() != wd:
            continue
        if len(r) == 24:
            prior[day][i] = r
        elif (i % 10 == 2) == dev:
            test[day][i] = r
    clients = sorted(next(iter(test.values())))
    Random(f"equal/{wd}").shuffle(clients)
    n = 10 if dev else 74
    outside = sorted(i for i in next(iter(prior.values())) if i % 10 <= 1)[:n]
    ids = {i: [] for i in clients}

    def avg(rows):
        return [round(fmean(v), 8) for v in zip(*rows, strict=True)]

    for take, d in zip(assignments(clients, n), sorted(prior), strict=True):
        for i in take:
            ids[i].append(prior[d][i])
    local = {i: avg(v) for i, v in ids.items()}

    def common(v):
        return dict.fromkeys(clients, avg(v))

    arms = dict(
        teacher=common([r[i] for d, r in sorted(prior.items()) for i in outside]),
        own=local,
        pool=common([x for v in ids.values() for x in v]),
        matched=common([r[i] for d, r in sorted(prior.items()) for i in clients[:n]]),
        swap={i: local[clients[j - 1]] for j, i in enumerate(clients)},
    )
    return arms, [test[d] for d in sorted(test)]


def deployment(days, models, wd, seed):
    order = sorted(days[0])
    Random(f"visit/{wd}/{seed}").shuffle(order)
    h = {i: [] for i in order}
    scores = defaultdict(list)
    schedules = []
    for x in days:
        states = {i: s.estimate(h[i], models[i]) for i in order}

        def key(i):
            v = states[i][1]
            return -round(v, 8) if v is not None else float("-inf")

        ids = sorted(order, key=key)[: len(order) // 4]
        schedules.append(ids)
        selected = set(ids)
        for i in order:
            scores[i].append(s.outcome(x[i], models[i], states[i][0], i in selected))
            if i in selected:
                h[i].append((x[i][2], x[i][10]))
    losses = [fmean(scores[i]) for i in sorted(order)]
    return dict(loss=fmean(losses), client=losses, schedules=schedules)


def load():
    p = ROOT / "cost_hours.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "a2b6e4c0414f975247a805714cc982df6831d291d8051027958d94209fa0a7dc"
    ):
        raise ValueError("bad file")
    return lc.parse(p.read_text().splitlines())


def contrast(records, k, ref):
    values = [[r[k]["loss"] - r[ref]["loss"] for r in g] for g in records]
    day = list(map(fmean, values))
    paired = list(map(fmean, zip(*values, strict=True)))
    diffs = [
        round(x - y, 12)
        for g in records
        for r in g
        for x, y in zip(r[k]["client"], r[ref]["client"], strict=True)
    ]
    different = fmean(
        len(set(a) ^ set(b))
        for g in records
        for r in g
        for a, b in zip(r[k]["schedules"], r[ref]["schedules"], strict=True)
    )
    return dict(
        day=day,
        gain=fmean(day),
        paired=paired,
        span=[min(paired), max(paired)],
        wins=sum(x > 0 for x in diffs),
        ties=diffs.count(0),
        win_rate=fmean(x > 0 for x in diffs),
        difference=different,
        passed=min(day) > 0 and fmean(day) >= 0.005 and sum(x > 0 for x in paired) >= 6,
    )


def run():
    data = load()
    records = []
    for wd in [0, 3]:
        a, d = prepare(data, False, wd)
        if len(a["own"]) != 259 or len(d) != 12:
            raise ValueError("incomplete sample")
        records.append(
            [{k: deployment(d, v, wd, j) for k, v in a.items()} for j in range(8)]
        )
    unions = [
        [
            sum(
                len(set().union(*(arm["schedules"][j] for arm in r.values())))
                for j in range(12)
            )
            for r in g
        ]
        for g in records
    ]
    comparisons = {
        ref: {k: contrast(records, k, ref) for k in records[0][0] if k != ref}
        for ref in ["teacher", "own"]
    }
    cost = {k: fmean(r[k]["loss"] for g in records for r in g) for k in records[0][0]}
    return dict(
        summary=dict(
            loss=cost,
            external=all(
                comparisons["teacher"][k]["passed"] for k in ["own", "matched", "pool"]
            ),
            pairing=all(v["passed"] for v in comparisons["own"].values()),
            unions=unions,
            comparisons=comparisons,
        ),
        records=records,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), separators=(",", ":")))
