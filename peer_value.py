"""Compare a peer-led mixed batch with unrestricted individual acquisition."""

import csv
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from random import Random
from statistics import mean
import sys
from zipfile import ZipFile

from forge_author import choices, read
from local_check import ROOT, ZIP, error
from plant_cases import BASE, TEST, BATCHES, describe, distances

SHA = "08348418ba9216e471a895c0770d05fe73c6d1ba2b798edee70f8abf28d390a8"
YEARS = (2012, 2013)
CANDIDATES = range(12, 21)
KEYS = ("G", "E", "H", "uniform", "A", "original")


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != ZIP:
        raise ValueError("archive changed")
    with ZipFile(path) as f:
        for year in YEARS:
            rows = csv.DictReader(f.read(f"gt_{year}.csv").decode().splitlines())
            for r in rows:
                yield ",".join(
                    [str(year), *[r[k] for k in "AT AP AH AFDP TEY".split()]]
                )


@cache
def panels(year):
    path = ROOT / "turbine_early.csv"
    if year not in YEARS or sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("wrong sample")
    data = [
        tuple(map(float, r[1:]))
        for r in csv.reader(path.read_text().splitlines())
        if int(r[0]) == year
    ]
    out = []
    for i in range(len(data) // 45):
        t = data[45 * i : 45 * i + 45]
        Random(f"local-check/{year}/{i}").shuffle(t)
        out.append(t)
    return out


@cache
def original():
    return read("freeze")["records"][1]["policies"]["initial"]


def plan(rows):
    info = describe(rows)
    d = distances(rows)
    base = [min(d[i][j] for j in BASE) for i in TEST]

    def cost(ids):
        return sum(
            min(v, *[d[i][j] for j in ids]) for i, v in zip(TEST, base, strict=True)
        )

    def add(pool, n, chosen=()):
        pick = list(chosen)
        for _ in range(n):
            gaps = [min(d[i][j] for j in BASE + pick) for i in TEST]
            pick.append(
                max(
                    (j for j in pool if j not in pick),
                    key=lambda t: sum(
                        max(0, g - d[i][t]) for i, g in zip(TEST, gaps, strict=True)
                    ),
                )
            )
        return pick

    a, b = (BATCHES[info[k]] for k in ("a", "b"))

    def mix(z):
        return a if z == a else add(a, 2, add(z, 1))

    g = add(CANDIDATES, 3)
    e = list(min(combinations(CANDIDATES, 3), key=cost))
    h = mix(next(c for c in BATCHES if g[0] in c))
    initial = mix(BATCHES[choices(original(), info)[0]])
    return dict(
        A=a,
        M=mix(b),
        G=g,
        E=e,
        H=h,
        original=initial,
        **{f"arm{i}": mix(c) for i, c in enumerate(BATCHES)},
    )


def assess(rows):
    actions = plan(rows)
    d = distances(rows)

    def total(ids):
        return sum(error(rows, d, i, BASE + ids) for i in TEST)

    before = total([])
    if before <= 0:
        raise ValueError("zero error")
    loss = {k: 100 * total(v) / before for k, v in actions.items()}
    loss["uniform"] = mean(loss[f"arm{i}"] for i in range(3))
    return dict(
        actions=actions,
        loss=loss,
        changed={k: set(v) != set(actions["M"]) for k, v in actions.items()},
    )


def describe_gains(records):
    out = {}
    for k in KEYS:
        gains = [r["loss"][k] - r["loss"]["M"] for r in records]
        out[k] = dict(
            gain=mean(gains),
            improvement=sum(max(0, x) for x in gains),
            harm=sum(max(0, -x) for x in gains),
            oracle_gain_over_comparator=mean(max(0, x) for x in gains),
            changed=sum(r["changed"].get(k, False) for r in records)
            if k != "uniform"
            else None,
        )
    return out


def intervals(groups):
    rng = Random(38104)
    values = [
        [[r["loss"][k] - r["loss"]["M"] for k in KEYS] for r in g] for g in groups
    ]
    draws = []
    for _ in range(5000):
        sample = [row for g in values for row in rng.choices(g, k=len(g))]
        draws.append([sum(c) / len(c) for c in zip(*sample, strict=True)])
    return {
        k: [sorted(c)[124], sorted(c)[4874]]
        for k, c in zip(KEYS, zip(*draws, strict=True), strict=True)
    }


def run():
    groups = [[assess(b) for b in panels(y)] for y in YEARS]
    yearly = [describe_gains(g) for g in groups]
    combined = groups[0] + groups[1]
    pooled = describe_gains(combined)

    def clear(k):
        return pooled[k]["gain"] >= 0.25 and all(y[k]["gain"] > 0 for y in yearly)

    passed = all(y["G"]["changed"] >= 20 for y in yearly) and all(
        clear(k) for k in KEYS[:4]
    )
    return dict(
        passed=passed,
        revision_supported=passed and clear("original"),
        loss={k: mean(r["loss"][k] for r in combined) for k in ("M", *KEYS)},
        intervals=intervals(groups),
        pooled=pooled,
        yearly=yearly,
        records=groups,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
