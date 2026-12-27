"""Check one suggestion using a real label within a three-measurement budget."""

from functools import cache
from hashlib import sha256
import csv
import json
from pathlib import Path
from random import Random
from statistics import mean
import sys
from zipfile import ZipFile

from plant_cases import ROOT, BATCHES, BASE, TEST, describe, distances, nearest

ZIP = "55fdb1acc25f05bd9c77aac285c424e9154ffb0dbf1bbadb56b69a1142231295"
SHA = "23f9654e923edaa2d42abe2e9e2eb64e83c76735bd635ddd0f57c12d07ae9b21"


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != ZIP:
        raise ValueError("zip changed")
    with ZipFile(path) as f:
        for year, n in [(2011, 1080), (2014, 7158), (2015, 7384)]:
            data = csv.DictReader(f.read(f"gt_{year}.csv").decode().splitlines())
            for i, r in enumerate(data):
                if i >= n:
                    break
                yield ",".join(
                    [str(year), *[r[k] for k in "AT AP AH AFDP TEY".split()]]
                )


@cache
def panels(year):
    path = ROOT / "turbine.csv"
    if sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("turbine extract changed")
    data = [
        tuple(map(float, r[1:]))
        for r in csv.reader(path.read_text().splitlines())
        if int(r[0]) == year
    ]
    blocks = []
    for i in range(len(data) // 45):
        b = data[45 * i : 45 * i + 45]
        Random(f"local-check/{year}/{i}").shuffle(b)
        blocks.append(b)
    return blocks


def error(rows, d, i, ids):
    return abs(rows[i][-1] - mean(rows[j][-1] for j in nearest(d[i], ids)))


def plan(rows):
    d = distances(rows)
    p = describe(rows)
    a, b = [BATCHES[p[k]] for k in ("a", "b")]

    def best(pool, known):
        gaps = [min(d[i][j] for j in known) for i in TEST]
        return max(
            pool,
            key=lambda t: sum(
                max(0, g - d[i][t]) for i, g in zip(TEST, gaps, strict=True)
            ),
        )

    k = best(b, BASE)
    if a == b:
        return a, b, a, k, None
    mixed = [k]
    for _ in range(2):
        mixed.append(best([j for j in a if j not in mixed], BASE + mixed))

    def loo(extra):
        return sum(error(rows, d, i, [j for j in BASE if j != i] + extra) for i in BASE)

    return a, b, mixed, k, loo([k]) < loo([])


def score(rows):
    a, b, m, k, yes = plan(rows)
    d = distances(rows)

    def total(batch):
        return sum(error(rows, d, i, BASE + batch) for i in TEST)

    before = total([])
    if before <= 0:
        raise ValueError("zero denominator")
    la, lb, lm = [100 * (total(bat) / before) for bat in (a, b, m)]
    return dict(
        probe=k, accept=yes, actions=[a, b, m], loss=[la, lb, lm, lb if yes else lm]
    )


def gains(vals):
    count = sum(y is not None for *_, y in vals)
    take = sum(bool(y) for *_, y in vals)
    a, b, m, t = (sum(v[j] for v in vals) / len(vals) for j in range(4))
    return [a - t, b - t, m - t, m + (b - m) * take / (count or 1) - t]


def summary(data):
    v = [(*r["loss"], r["accept"]) for r in data]
    return dict(
        n=len(v),
        yes=sum(y is True for *_, y in v),
        no=sum(y is False for *_, y in v),
        loss=[mean(c) for c in list(zip(*v, strict=True))[:4]],
        gain=gains(v),
        oracle=mean(min(b, m) for _, b, m, _, _ in v),
        fixes=sum(t < m for _, _, m, t, _ in v),
        harms=sum(t > m for _, _, m, t, _ in v),
    )


def passed(yearly, pooled, counts):
    return (
        min(pooled[:3]) >= 0.25
        and pooled[3] > 0
        and all(min(v[:3]) > 0 for v in yearly)
        and min(min(t) for t in counts) >= 10
    )


def pool(gs, ns):
    return [
        sum(g * n for g, n in zip(v, ns, strict=True)) / sum(ns)
        for v in zip(*gs, strict=True)
    ]


def run():
    years = (2014, 2015)
    data = [[score(t) for t in panels(y)] for y in years]
    info = [summary(d) for d in data]
    for year, s in zip(years, info, strict=True):
        s["repeated_inputs"] = 45 * s["n"] - len(
            {r[:-1] for b in panels(year) for r in b}
        )
    gs = [s["gain"] for s in info]
    sizes = [len(d) for d in data]
    pooled = pool(gs, sizes)
    vals = [[(*r["loss"], r["accept"]) for r in d] for d in data]
    rng = Random(38103)
    samples = [
        pool([gains(rng.choices(v, k=len(v))) for v in vals], sizes)
        for _ in range(5000)
    ]
    bounds = [[sorted(x)[124], sorted(x)[4874]] for x in zip(*samples, strict=True)]
    return dict(
        passed=passed(gs, pooled, [(s["yes"], s["no"]) for s in info]),
        gain=pooled,
        intervals=bounds,
        years=info,
        records=data,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
