"""Test whether protected revisits limit deterioration under shared budgets."""

import sys
import json
from decimal import Decimal
from pathlib import Path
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
        raise ValueError("archive changed")
    dates = {
        str(base + timedelta(days=i)): n == 4
        for n, base in [(4, date(2013, 1, 7)), (26, date(2014, 6, 30))]
        for i in range(7 * n)
        if i % 7 in (1, 5)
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
            source = dates[day]
            h = int(line[12:14])
            if not source and h % 2 == 0 and h not in [4, 18]:
                continue
            fields = line.strip().replace(b",", b".").split(b";")
            for i in range(1, 371):
                if i % 10 <= 1 if source else i % 10 == 2 or (not dev and i % 10 >= 3):
                    rows[i, day].append(round(log1p(float(fields[i])), 8))
    for (i, day), r in sorted(rows.items()):
        assert len(r) == (24 if dates[day] else 14)
        yield ",".join(map(str, [i, day, *r]))


def visits(days, u, wd, seed, k):
    order = sorted(days[0])
    Random(f"visit/{wd}/{seed}").shuffle(order)
    last = {i: -1 for i in order}
    h = {i: [] for i in order}
    totals = {i: [] for i in order}
    logs = []
    for t, x in enumerate(days):
        ids = s.allocate(order, t, h, u, k)
        if t >= 5 and k in ("reserve", "random"):
            b = len(ids) // 4
            core = ids[:-b]
            keep = set(core)
            pool = [i for i in order if i not in keep]
            if k == "random":
                extra = Random(f"reserve/{wd}/{seed}/{t}").sample(pool, b)
            else:
                extra = sorted(pool, key=last.get)[:b]
            ids = core + extra
        chosen = set(ids)
        for i in order:
            totals[i].append(s.outcome(x[i], u, s.estimate(h[i], u)[0], i in chosen))
            if i in chosen:
                h[i].append((x[i][2], x[i][10]))
                last[i] = t
        logs.append(ids)
    return [fmean(totals[i]) for i in sorted(order)], logs


def trial(data, dev, wd, seed):
    d = s.split({key: x for key, x in data.items() if key[0] % 10 >= 2}, dev, wd)
    u = lc.shape(data, wd)
    v = {k: visits(d, u, wd, seed, k) for k in ("adapt", "rotate", "reserve", "random")}
    return {
        k: dict(
            mae=fmean(a),
            harm=fmean(
                round(x - y, 12) >= 0.005
                for x, y in zip(a, v["rotate"][0], strict=True)
            ),
            strict=fmean(
                round(x - y, 12) > 0 for x, y in zip(a, v["rotate"][0], strict=True)
            ),
            seen=len(set().union(*ids[5:])),
            loss=a,
            schedule=ids,
        )
        for k, (a, ids) in v.items()
    }


def load():
    p = ROOT / "reserved_hours.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "cabc9c86699904c4c9d653dd926db274b3064b804c699622c9d0bffdf8594644"
    ):
        raise ValueError("file changed")
    return lc.parse(p.read_text().splitlines())


def gate(reduction, gains, extra):
    return (
        min(reduction) > 0
        and sum(Decimal(str(x)) for x in reduction) >= len(reduction) * Decimal("0.05")
        and min(gains) > 0
        and sum(Decimal(str(x)) for x in gains) >= len(gains) * Decimal("0.005")
        and extra <= 0.002
    )


def transitions(v, k):
    def harmed(a):
        return {
            i
            for i, (x, y) in enumerate(
                zip(v[a]["loss"], v["rotate"]["loss"], strict=True)
            )
            if round(x - y, 12) >= 0.005
        }

    base = harmed(k)
    protected = harmed("reserve")
    return len(base - protected), len(protected - base)


def run():
    data = load()
    records = [[trial(data, False, w, i) for i in range(8)] for w in (1, 5)]

    def summarize(items):
        def aggregate(k):
            return {
                label: fmean(v[k][label] for v in items)
                for label in ("mae", "harm", "strict", "seen")
            }

        stats = {k: aggregate(k) for k in items[0]}
        for k in ["adapt", "random", "rotate"]:
            pair = [transitions(v, k) for v in items]
            recovery = sum(a for a, b in pair)
            new = sum(b for a, b in pair)
            delta = [v[k]["mae"] - v["reserve"]["mae"] for v in items]
            stats[k].update(
                recovered=recovery,
                new=new,
                harm_reduction=(recovery - new) / (259 * len(items)),
                gain=fmean(delta),
                span=[min(delta), max(delta)],
            )
        return stats

    a, b = map(summarize, records)
    full = summarize(records[0] + records[1])
    passed = gate(
        [v["adapt"]["harm_reduction"] for v in [a, b]],
        [v["rotate"]["gain"] for v in [a, b]],
        -full["adapt"]["gain"],
    )
    targeted = (
        passed
        and full["random"]["harm_reduction"] >= 0.02
        and full["random"]["gain"] >= -0.002
    )
    return dict(
        summary=dict(passed=passed, targeted=targeted, pooled=full, weekday=[a, b]),
        records=records,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), separators=(",", ":")))
