"""Falsify a transferred daily profile with two independent meter readings."""

import json
from pathlib import Path
from random import Random
import sys
from plant_cases import ROOT
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from itertools import combinations
from math import log1p
from statistics import fmean
from zipfile import ZipFile

SHA = "f6c4d0e0df12ecdb9ea008dd6eef3518adb52c559d04a9bac2e1b81dcfc8d4e1"


def extract(path, dev=False):
    if sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("wrong archive")
    train = date(2013, 1, 7)
    start = date(2014, 1, 6)
    dates = {
        str(d): d
        for base in (train, start)
        for j in range(28)
        if (d := base + timedelta(days=j)).weekday() in (2, 6)
    }
    data = defaultdict(list)
    with ZipFile(path) as z, z.open("LD2011_2014.txt") as f:
        headers = next(f).decode().strip().split(";")[1:]
        assert headers == [f'"MT_{i:03}"' for i in range(1, 371)]
        for line in f:
            day = line[1:11].decode()
            if day > max(dates):
                break
            if day not in dates or line[15:20] != b"15:00":
                continue
            fields = line.decode().strip().replace(",", ".").split(";")
            for i in range(1, 371):
                if (
                    i % 10 in (0, 1)
                    if dates[day] < start
                    else (i % 10 == 2 if dev else 2 <= i % 10 <= 6)
                ):
                    r = data[i, day]
                    assert len(r) == int(line[12:14])
                    r.append(round(log1p(float(fields[i])), 8))
    for (i, day), r in sorted(data.items()):
        assert len(r) == 24
        yield ",".join(map(str, [i, day, *r]))


def parse(lines):
    d = {}
    for line in lines:
        i, day, *r = line.strip().split(",")
        d[int(i), day] = list(map(float, r))
    return d


def shape(data, wd):
    profiles = [
        x
        for (i, day), x in data.items()
        if i % 10 <= 1 and date.fromisoformat(day).weekday() == wd
    ]
    return [round(fmean(z), 8) for z in zip(*profiles, strict=True)]


PAIRS = list(combinations(range(0, 24, 2), 2))


def choose(u):
    return max(PAIRS, key=lambda p: round(abs(u[p[1]] - u[p[0]]), 8))


def decision(x, u, p):
    i, j = p
    a = round(x[j] - x[i], 8)
    b = round(u[j] - u[i], 8)
    return abs(round(a - b, 8)) < abs(a)


def loss(x, u, p):
    yes = decision(x, u, p)
    level = fmean(x[j] for j in p)
    base = fmean(u[j] for j in p)

    def score(w):
        return fmean(abs(x[j] - level - w * (u[j] - base)) for j in range(1, 24, 2))

    flat, peer = score(0), score(1)
    return dict(
        use=peer if yes else flat, peer=peer, flat=flat, half=score(0.5), adopt=yes
    )


def evaluate(x, u):
    p = choose(u)
    r = loss(x, u, p)
    i, j = sorted(p, key=u.__getitem__)
    sign = (x[j] - x[i]) * (u[j] - u[i]) > 0
    local = fmean(abs(x[k] - x[j if 8 <= k < 20 else i]) for k in range(1, 24, 2))
    return dict(
        ids=list(p),
        **r,
        local=local,
        sign=r["peer" if sign else "flat"],
        routine=loss(x, u, (2, 14))["use"],
        random=fmean(loss(x, u, q)["use"] for q in PAIRS),
    )


def collect(data, dev):
    models = {wd: shape(data, wd) for wd in [2, 6]}
    for (i, day), r in sorted(data.items()):
        if i % 10 == 2 if dev else 3 <= i % 10 <= 6:
            wd = date.fromisoformat(day).weekday()
            yield dict(meter=i, day=day, wd=wd, **evaluate(r, models[wd]))


def load():
    p = ROOT / "load_hours.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "12117d6fe049883e9c1b141e46c97a2f6a304ce627704daf587e2173195f661f"
    ):
        raise ValueError("wrong file")
    return parse(p.read_text().splitlines())


def retention(rows):
    plus = [(r["flat"] - r["peer"], r["adopt"]) for r in rows if r["flat"] > r["peer"]]
    minus = [(r["peer"] - r["flat"], r["adopt"]) for r in rows if r["flat"] < r["peer"]]

    def share(a, keep):
        return sum(v for v, b in a if b == keep) / sum(v for v, _ in a) if a else 0

    return dict(
        benefit=share(plus, True),
        prevented=share(minus, False),
        useful_kept=sum(y for v, y in plus),
        useful_refused=sum(not y for v, y in plus),
        harm_kept=sum(y for v, y in minus),
        harm_refused=sum(not y for v, y in minus),
        ties=len(rows) - len(plus) - len(minus),
    )


def run():
    d = load()
    rows = list(collect(d, False))
    by_day = {}
    for wd in (2, 6):
        sample = [r for r in rows if r["wd"] == wd]
        q = fmean(r["adopt"] for r in sample)
        for r in sample:
            r["matched"] = q * r["peer"] + (1 - q) * r["flat"]
        by_day[str(wd)] = dict(rate=q, **retention(sample))
    groups = defaultdict(list)
    for r in rows:
        groups[r["meter"]].append(r)
    if len(groups) != 148 or any(len(g) != 8 for g in groups.values()):
        raise ValueError("incomplete series")
    rng = Random(38108)
    draws = [rng.choices(range(148), k=148) for _ in range(5000)]
    primary = ["peer", "flat", "random", "matched"]
    extra = ["half", "sign", "local", "routine"]
    gains = {}
    for k in primary + extra:
        gains[k] = {}
        for wd in (2, 6, None):
            values = [
                fmean(v[k] - v["use"] for v in g if wd is None or v["wd"] == wd)
                for g in groups.values()
            ]
            ordered = sorted(sum(values[i] for i in s) / 148 for s in draws)
            gains[k][str(wd or "all")] = dict(
                mean=fmean(values), ci=[ordered[124], ordered[4874]]
            )
    passed = all(gains[k][w]["mean"] >= 0.005 for w in by_day for k in primary) and all(
        b["benefit"] >= 0.75 and b["prevented"] >= 0.50 for b in by_day.values()
    )
    specific = passed and all(
        gains[k]["all"]["mean"] >= 0.005
        and all(gains[k][w]["mean"] > 0 for w in by_day)
        for k in extra
    )
    return dict(
        summary=dict(days=by_day, gains=gains, selective=passed, specific=specific),
        profiles={str(wd): shape(d, wd) for wd in (2, 6)},
        rows=rows,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
