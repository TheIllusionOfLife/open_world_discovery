"""Allocate a limited number of evening measurements after receiving a profile."""

from pathlib import Path
import json
import sys
from plant_cases import ROOT
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from statistics import fmean, median
from math import log1p
from zipfile import ZipFile
import load_contrast as lc
from random import Random


def extract(path, dev=False):
    if sha256(path.read_bytes()).hexdigest() != lc.SHA:
        raise ValueError("wrong data")
    start = date(2014, 7, 7)
    days = {str(start + timedelta(days=j)): j for j in range(84) if j % 7 in (2, 6)}
    rows = defaultdict(list)
    with ZipFile(path) as z, z.open("LD2011_2014.txt") as f:
        next(f)
        for line in f:
            day = line[1:11].decode()
            if day > max(days):
                break
            if day not in days or line[15:20] != b"15:00":
                continue
            h = int(line[12:14])
            if h not in (4, 18) and (days[day] < 28 or h % 2 == 0):
                continue
            fields = line.strip().replace(b",", b".").split(b";")
            for i in range(1, 371):
                if i % 10 == 2 or (not dev and i % 10 >= 3):
                    rows[i, day].append(round(log1p(float(fields[i])), 8))
    for (i, day), r in sorted(rows.items()):
        assert len(r) == (2 if days[day] < 28 else 14)
        yield ",".join(map(str, [i, day, *r]))


def run_policy(x, u, h):
    y = x[2]
    b = x[10]
    candidates = h
    decisions = [
        abs(round(c - a - (u[18] - u[4]), 8)) < abs(round(c - a, 8))
        for a, c in candidates
    ]
    accept = sum(decisions) > 2 or sum(decisions) == 2 and decisions[-1]
    profile = [u[j] - u[4] for j in range(24)]
    expected = profile[18] * accept
    diff = b - y
    q = abs(round(diff - profile[18], 8)) < abs(round(diff, 8))
    t = [1, 3, 4, 5, 7, 9, 11, 13, 15, 17, 18, 19, 21, 23]

    def loss(w, v):
        return fmean(
            abs(a - (y + w + v * profile[j]))
            for a, j in zip(x, t, strict=True)
            if j % 2
        )

    return dict(
        single=loss(0, accept),
        double=loss((diff - profile[18] * q) / 2, q),
        now=abs(y - median(r[0] for r in h)),
        past=fmean(abs(a - median(r[0] for r in h)) for a, c in h),
        risk=fmean(abs((c - a) - expected) for a, c in h),
    )


def collect(data, dev):
    old = lc.load()
    for wd in [2, 6]:
        u = lc.shape(old, wd)
        g = defaultdict(list)
        for (i, d), x in sorted(data.items()):
            if (i % 10 == 2) == dev and date.fromisoformat(d).weekday() == wd:
                g[i].append(x)
        for z in range(4, 12):
            rows = [dict(id=i, **run_policy(r[z], u, r[:4])) for i, r in g.items()]
            yield wd, z, rows


def choose(rows, k):
    return [
        r["id"]
        for r in sorted(rows, key=lambda r: (-round(r[k], 8), r["id"]))[
            : len(rows) // 4
        ]
    ]


def cost(rows, ids):
    return fmean(r["double"] if r["id"] in ids else r["single"] for r in rows)


def uniform(rows):
    q = (len(rows) // 4) / len(rows)
    return fmean((1 - q) * r["single"] + q * r["double"] for r in rows)


def load():
    p = ROOT / "quota_hours.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "9e327f79f3dc4e1fcb6cabe650cecaf4f5fc255de61dd92acfbf857372936258"
    ):
        raise ValueError("source changed")
    return lc.parse(p.read_text().splitlines())


def change_units(row):
    # Inputs and profiles have eight decimal places. Centering uses two
    # readings and the score averages 12 absolute errors.
    return round((row["double"] - row["single"]) * 2 * 12 * 10**8)


def evaluate(groups):
    days = []
    schedules = [choose(g, "now") for _, _, g in groups]
    for wd, z, g in groups:
        actions = {k: choose(g, k) for k in ["now", "past", "risk"]}
        actions["oracle"] = [
            r["id"] for r in sorted(g, key=change_units)[: len(g) // 4]
        ]
        loss = {k: cost(g, set(v)) for k, v in actions.items()}
        loss["uniform"] = uniform(g)
        loss["matched"] = fmean(cost(g, set(v)) for v in schedules)
        loss["none"] = cost(g, set())
        loss["all"] = fmean(r["double"] for r in g)
        harms = {
            k: sum(change_units(r) > 0 and r["id"] in v for r in g)
            for k, v in actions.items()
        }
        overlap = {k: len(set(actions["now"]) & set(v)) for k, v in actions.items()}
        days.append(
            dict(
                wd=wd, week=z, actions=actions, loss=loss, overlap=overlap, harms=harms
            )
        )
    return days


def run():
    groups = list(collect(load(), False))
    if len(groups) != 16 or any(len(g) != 259 for w, z, g in groups):
        raise ValueError("missing allocation units")
    days = [d for wd in (2, 6) for d in evaluate([a for a in groups if a[0] == wd])]
    rng = Random(38110)
    draws = [rng.choices(range(8), k=8) for _ in range(5000)]
    labels = ["past", "risk", "uniform", "matched"]
    stats = {}
    for k in labels + ["all", "none", "oracle"]:
        g = [d["loss"][k] - d["loss"]["now"] for d in days]
        v = [(wed + sun) / 2 for wed, sun in zip(g[:8], g[8:], strict=True)]
        ci = sorted(fmean(v[j] for j in s) for s in draws)
        stats[k] = dict(
            gain=fmean(v),
            by_day=[fmean(g[:8]), fmean(g[8:])],
            wins=sum(x > 0 for x in g),
            ci=[ci[124], ci[4874]],
            room=fmean(d["loss"][k] - d["loss"]["oracle"] for d in days),
        )
    difference = fmean(2 * (64 - d["overlap"]["risk"]) for d in days)
    passed = difference >= 20 and all(
        stats[k]["gain"] >= 0.005 and min(stats[k]["by_day"]) > 0 for k in labels
    )
    return dict(
        summary=dict(
            loss=fmean(d["loss"]["now"] for d in days),
            difference=difference,
            harms=sum(d["harms"]["now"] for d in days),
            stats=stats,
            passed=passed,
        ),
        days=days,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
