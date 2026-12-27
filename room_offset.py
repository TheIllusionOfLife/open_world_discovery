"""Measure representative conditions to calibrate transferred room equations."""

import json
import sys
from pathlib import Path
from plant_cases import ROOT
import csv
from hashlib import sha256
from io import TextIOWrapper
from zipfile import ZipFile
from datetime import timedelta
from math import dist
from itertools import combinations
from statistics import fmean
from random import Random
from room_order import FIRST, SOURCE, SENSORS, columns
from rival_probe import fit, predict

TRIPLES = list(combinations(range(9), 3))


def extract(path, count=136):
    if sha256(path.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("source changed")
    with ZipFile(path) as z, z.open("energydata_complete.csv") as f:
        for i, r in enumerate(csv.DictReader(TextIOWrapper(f))):
            j = i - 42
            if j >= count * 144:
                break
            if j < 0 or j % 3:
                continue
            assert r["date"] == str(FIRST + timedelta(minutes=10 * j))
            yield ",".join(
                [
                    r["date"],
                    *[r[k] for k in SENSORS + columns("1" if j < 8 * 144 else "59")],
                ]
            )


def days(lines):
    rows = [tuple(map(float, r[1:])) for r in csv.reader(lines)]
    return [rows[i : i + 48] for i in range(0, len(rows), 48)]


def source(d):
    rows = sum(d[:8], [])
    return [fit(rows, t) for t in [0, 1]]


def panel(d, i, room):
    rows = [(*r[:6], *r[6 + 2 * room : 8 + 2 * room]) for r in d[i]]
    Random(f"offset/{i}").shuffle(rows)
    return rows


def select(x):
    cols = list(zip(*x, strict=True))

    def z(c):
        return [(v - min(c)) / (max(c) - min(c) or 1) for v in c]

    u = list(map(z, cols))
    ref = [fmean(c[9:]) for c in u]

    def cost(ids):
        return round(dist([fmean(c[j] for j in ids) for c in u], ref), 10)

    return min(TRIPLES, key=cost)


def assess(rows, t, model, ids):
    y = [r[6 + t] for r in rows]
    a = [predict(model, r) for r in rows]
    b = fit([rows[j] for j in ids], t)
    local = [predict(b, r) for r in rows]

    def mae(p):
        return fmean(abs(v - y[i]) for i, v in enumerate(p) if i >= 9)

    def offset(s):
        return fmean(y[i] - a[i] for i in s)

    def loss(s):
        shift = offset(s)
        return mae([v + shift for v in a])

    return dict(
        cal=loss(ids),
        random=fmean(loss(k) for k in TRIPLES),
        local=mae(local),
        blend=mae([(p + q) / 2 for p, q in zip(a, local, strict=True)]),
        raw=mae(a),
        flat=mae([fmean(y[i] for i in ids)] * 48),
    )


def load():
    p = ROOT / "room_levels.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "9d9db35a17ea14be69c91b873d1cf25b9735767b7700feed9b5b3973856a3d6e"
    ):
        raise ValueError("wrong records")
    return days(p.read_text().splitlines())


def sample(d, start):
    models = source(d)
    records = []
    for i in range(start, min(start + 8, len(d))):
        for s in range(2):
            r = panel(d, i, s)
            ids = select([x[:6] for x in r])
            records.append(
                dict(
                    day=i,
                    room=[5, 9][s],
                    ids=list(ids),
                    loss=[assess(r, t, m, ids) for t, m in enumerate(models)],
                )
            )
    return records


def good(rooms, t):
    return min(rooms) > 0 and fmean(rooms) >= [0.01, 0.1][t]


def run():
    d = load()
    records = [r for start in range(16, 136, 8) for r in sample(d, start)]
    rng = Random(38107)
    draws = [rng.choices(range(15), k=15) for _ in range(5000)]
    summary = {}
    for t, label in enumerate(("T", "RH")):
        losses = [r["loss"][t] for r in records]
        by_policy = {}
        for k in ("random", "raw", "local", "flat", "blend"):
            g = [r[k] - r["cal"] for r in losses]
            a = [fmean(g[i : i + 16]) for i in range(0, len(g), 16)]
            b = sorted(fmean(a[j] for j in draw) for draw in draws)
            rooms = [fmean(g[s::2]) for s in range(2)]
            by_policy[k] = dict(
                gain=fmean(g),
                rooms=rooms,
                ci=[b[124], b[4874]],
                wins=sum(x > 0 for x in g),
                harms=sum(x < 0 for x in g),
                passed=good(rooms, t),
            )
        summary[label] = dict(
            cal=fmean(r["cal"] for r in losses), comparisons=by_policy
        )
    cal = all(
        summary[t]["comparisons"][k]["passed"]
        for t in summary
        for k in ["raw", "random"]
    )
    adopt = all(
        r["passed"] for v in summary.values() for r in v["comparisons"].values()
    )
    return dict(
        summary=dict(conditions=summary, calibration=cal, adoption=adopt),
        records=records,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
