"""Transfer a pressure-level choice between stations without transferring estimates."""

import json
from collections import defaultdict
from datetime import date
from hashlib import sha256
from heapq import nsmallest
from math import log
from pathlib import Path
from random import Random
from statistics import fmean
import sys
from zipfile import ZipFile
from plant_cases import ROOT

P = (850, 700, 500, 400, 300, 250, 200, 150, 100, 70, 50)
A = (850, 500, 100, 50)
Q = (300, 200)
T = (400, 250, 150)
SITES = (
    (72493, 2010, 2015),
    (72694, 2016, 2017),
    (72293, 2018, 2019),
    (72797, 2018, 2019),
)
FILE = ROOT / "igra_west.csv"
SHA = "b81e97174cfeec92c4a826f59e11589381809e507b2728956bc1e4b53db904bc"


def profiles(folder, station, start, end, hour=12, levels=P):
    name = f"USM000{station}-data.txt"
    with ZipFile(folder / (name + ".zip")) as z, z.open(name) as f:
        while b := f.readline():
            if not b.startswith(("#USM000" + str(station)).encode()):
                raise ValueError("bad station")
            year = int(b[13:17])
            if year > end:
                break
            count = int(b[32:36])
            if year < start or int(b[24:26]) != hour:
                for _ in range(count):
                    f.readline()
                continue
            day = b[13:23].decode().replace(" ", "")
            values = {}
            for _ in range(count):
                r = f.readline()
                if r[:1] != b"1":
                    continue
                p, rem = divmod(int(r[9:15]), 100)
                t = int(r[22:27])
                if not rem and p in levels and t not in (-8888, -9999):
                    if p in values and t != values[p]:
                        raise ValueError("conflicting temperature")
                    values[p] = t
            if len(values) == len(levels):
                yield ",".join(map(str, [station, day, *(values[p] for p in levels)]))


def read(path, digest, sites, levels=P):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("changed temperatures")
    g = defaultdict(list)
    for line in path.read_text().splitlines():
        station, day, *vals = line.split(",")
        date.fromisoformat(day)
        g[int(station)].append((day, dict(zip(levels, map(int, vals), strict=True))))
    result = []
    for site, first, last in sites:
        r = g.pop(site)
        times = [d for d, t in r]
        if times != sorted(set(times)) or not all(
            first <= int(d[:4]) <= last for d in times
        ):
            raise ValueError("dates")
        result.append(r)
    if g:
        raise ValueError("extra station")
    return result


def load():
    return read(FILE, SHA, SITES)


def line(p, a, b, ta, tb):
    return ta + (tb - ta) * log(p / a) / log(b / a)


def loss(h, q):
    levels = sorted((*A, q))

    def err(p):
        lo = max(t for t in levels if t < p)
        hi = min(t for t in levels if t > p)
        return abs(h[p] - line(p, lo, hi, h[lo], h[hi])) / 10

    return fmean(map(err, T))


def anchors(h):
    return tuple(h[p] for p in A)


def slope(obs):
    a, b, c, d = obs
    return min(
        range(2),
        key=lambda i: round(
            abs(line(Q[i], 500, 850, b, a) - line(Q[i], 100, 50, c, d)) / 10, 10
        ),
    )


def best(rows):
    return min(range(2), key=lambda j: round(fmean(z[j] for _, _, z in rows), 10))


def library(source):
    r = [(day, anchors(h), [loss(h, q) for q in Q]) for day, h in source]
    return (
        r,
        best(r),
        {
            m: best([v for v in r if v[0][4:6] == m])
            for m in sorted({d[4:6] for d, _ in source})
        },
    )


def decide(obs, bank):
    a, b, c, d = obs

    def distance(row):
        i, j, k, z = row[1]
        return (a - i) ** 2 + (b - j) ** 2 + (c - k) ** 2 + (d - z) ** 2

    # Source order is chronological; nsmallest is stable.
    return best(nsmallest(50, bank[0], key=distance))


def assign(ys, ids):
    """Expected loss of random reassignment and loss at its post hoc optimum."""
    p = fmean(ids)
    top = set(
        sorted(range(len(ys)), key=lambda i: ys[i][0] - ys[i][1], reverse=True)[
            : sum(ids)
        ]
    )
    return [(1 - p) * a + p * b for a, b in ys], [
        y[int(i in top)] for i, y in enumerate(ys)
    ]


def evaluate(sample, bank):
    groups = defaultdict(list)
    for day, h in sample:
        obs = anchors(h)
        actions = dict(
            cases=decide(obs, bank),
            fixed=bank[1],
            calendar=bank[2][day[4:6]],
            slope=slope(obs),
        )
        y = [loss(h, q) for q in Q]
        v = {k: y[i] for k, i in actions.items()}
        v.update(uniform=fmean(y), oracle=min(y))
        groups[day[:6]].append(
            dict(
                day=day,
                choice=actions["cases"],
                slope=actions["slope"],
                errors=y,
                loss=v,
            )
        )
    for rows in groups.values():
        expected, optimal = assign(
            [r["errors"] for r in rows], [r["choice"] for r in rows]
        )
        for r, e, o in zip(rows, expected, optimal, strict=True):
            r["loss"].update(matched=e, optimal=o)
    return [r for rows in groups.values() for r in rows]


RIVALS = ("fixed", "calendar", "uniform", "matched", "slope")


def mean_maps(rows):
    return {k: fmean(r[k] for r in rows) for k in rows[0]}


def stats(rows):
    means = mean_maps([r["loss"] for r in rows])
    constant = [fmean(r["errors"][i] for r in rows) for i in range(2)]
    return dict(
        n=len(rows),
        p200=fmean(r["choice"] for r in rows),
        loss=means,
        constant=constant,
        best_constant=min(constant),
        ceiling=means["matched"] - means["optimal"],
        gain={k: means[k] - means["cases"] for k in RIVALS},
    )


def blocks(rows, base, others):
    monthly = defaultdict(list)
    for r in rows:
        monthly[r["day"][:6]].append(r["loss"])
    return {
        m: dict(n=len(z), sums={k: sum(x[k] - x[base] for x in z) for k in others})
        for m, z in monthly.items()
    }


def intervals(data, seed, others):
    months = sorted(data[0])
    if len(months) != 24 or any(sorted(d) != months for d in data):
        raise ValueError("missing month")
    rng = Random(seed)
    draws = {k: [] for k in others}
    for _ in range(5000):
        picked = rng.choices(months, k=24)
        for k in others:
            draws[k].append(
                fmean(
                    sum(d[m]["sums"][k] for m in picked)
                    / sum(d[m]["n"] for m in picked)
                    for d in data
                )
            )
    return {k: [sorted(y)[i] for i in (125, 4874)] for k, y in draws.items()}


def varied(fractions):
    return all(0.05 <= p <= 0.95 for p in fractions)


def gate(gain, sites, proportions):
    return varied(proportions) and all(
        gain[k] >= (0.05 if k == "slope" else 0.10) and min(r[k] for r in sites) > 0
        for k in RIVALS
    )


def package(x):
    if isinstance(x, float):
        return round(x, 9)
    if isinstance(x, dict):
        return {k: package(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [package(v) for v in x]
    return x


def run():
    s, d, *held = load()
    bank = library(s)
    results = [evaluate(z, bank) for z in held]
    site = list(map(stats, results))
    gains = [x["gain"] for x in site]
    mean = mean_maps(gains)
    prop = [x["p200"] for x in site]
    monthly = [blocks(z, "cases", RIVALS) for z in results]
    linked = (
        varied(prop) and mean["matched"] >= 0.1 and min(g["matched"] for g in gains) > 0
    )
    missing = [
        (date(b + 1, 1, 1) - date(a, 1, 1)).days - len(rows)
        for (_, a, b), rows in zip(SITES, [s, d, *held], strict=True)
    ]
    summary = dict(
        passed=gate(mean, gains, prop),
        linked=linked,
        gain=mean,
        limitations_of_assignment=fmean(z["ceiling"] for z in site) < 0.1,
        ci=intervals(monthly, 38116, RIVALS),
        site=site,
        missing=missing,
    )
    return package(
        dict(
            summary=summary,
            fixed=bank[1],
            calendar=bank[2],
            dev=stats(evaluate(d, bank)),
            months=monthly,
            records=results,
        )
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        for site in SITES:
            for record in profiles(Path(sys.argv[2]), *site):
                print(record)
    else:
        print(json.dumps(run(), separators=(",", ":")))
