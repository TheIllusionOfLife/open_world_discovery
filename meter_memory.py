"""Does the current contrast matter beyond a meter's past decisions?"""

import json
from pathlib import Path
from random import Random
import sys
from plant_cases import ROOT
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from statistics import fmean
from math import log1p
from zipfile import ZipFile
import load_contrast as lc


def extract(path, dev=False):
    if sha256(path.read_bytes()).hexdigest() != lc.SHA:
        raise ValueError("wrong data")
    start = date(2014, 4, 7)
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
                if i % 10 == 2 or (not dev and i % 10 >= 7):
                    rows[i, day].append(round(log1p(float(fields[i])), 8))
    for (i, day), r in sorted(rows.items()):
        assert len(r) == (2 if days[day] < 28 else 14)
        yield ",".join(map(str, [i, day, *r]))


def series(rows, u):
    p = lc.choose(u)
    assert p == (4, 18)
    history = []
    results = []
    for i, r in enumerate(rows):
        if i < 4:
            x = [None] * 24
            x[4], x[18] = r
            history.append(lc.decision(x, u, p))
            continue
        x = [None] * 24
        for j, v in zip(
            [1, 3, 4, 5, 7, 9, 11, 13, 15, 17, 18, 19, 21, 23], r, strict=True
        ):
            x[j] = v
        item = lc.loss(x, u, p)

        def vote(a):
            return sum(a) > 2 or sum(a) == 2 and a[-1]

        for label, bit in [
            ("first", vote(history[:4])),
            ("last", history[-1]),
            ("roll", vote(history[-4:])),
        ]:
            item[label] = item["peer"] if bit else item["flat"]
        results.append(item)
        history.append(item["adopt"])
    q = fmean(history[4:])
    for item in results:
        item["yoked"] = q * item["peer"] + (1 - q) * item["flat"]
    return results


def collect(data, dev):
    old = lc.load()
    out = []
    for wd in [2, 6]:
        u = lc.shape(old, wd)
        g = defaultdict(list)
        for (i, d), x in sorted(data.items()):
            if (i % 10 == 2) == dev and date.fromisoformat(d).weekday() == wd:
                g[i].append(x)
        for i, r in g.items():
            out.append(dict(meter=i, wd=wd, results=series(r, u)))
    return out


def changed(g):
    return len({r["adopt"] for r in g}) > 1


def ceiling(g):
    changes = sorted(x["peer"] - x["flat"] for x in g)
    return fmean(x["yoked"] - x["flat"] for x in g) - sum(
        changes[: sum(x["adopt"] for x in g)]
    ) / len(g)


def load():
    path = ROOT / "meter_weeks.csv"
    if (
        sha256(path.read_bytes()).hexdigest()
        != "3c18936b3a778bedf56cd1dae6552443cf67effcc60a59914d8ebaa4cde17c3c"
    ):
        raise ValueError("wrong cohort")
    return lc.parse(path.read_text().splitlines())


def run():
    z = collect(load(), False)
    rng = Random(38109)
    draws = [rng.choices(range(111), k=111) for _ in range(5000)]
    primary = ["first", "last", "roll", "yoked"]
    info = {}
    for wd in (2, 6, None):
        group = defaultdict(list)
        for row in z:
            if wd is None or wd == row["wd"]:
                group[row["meter"]].append(row["results"])
        if len(group) != 111 or any(
            len(s) != (2 if wd is None else 1) or any(len(g) != 8 for g in s)
            for s in group.values()
        ):
            raise ValueError("missing series")
        groups = [g for s in group.values() for g in s]
        members = [[r for g in s for r in g] for s in group.values()]
        stats = {}
        for k in primary + ["peer", "flat"]:
            paired = [fmean(x[k] - x["use"] for x in m) for m in members]
            b = sorted(fmean(paired[j] for j in draw) for draw in draws)
            stats[k] = dict(
                gain=fmean(paired),
                ci=[b[124], b[4874]],
                wins=fmean(max(0, x[k] - x["use"]) for g in groups for x in g),
                oracle=fmean(
                    x[k] - min(x["flat"], x["peer"]) for g in groups for x in g
                ),
            )
        info[str(wd or "all")] = dict(
            switching=sum(any(changed(g) for g in sets) for sets in group.values()),
            best_shuffle=fmean(map(ceiling, groups)),
            over_best_constant=fmean(
                min(fmean(x[k] for x in g) for k in ["peer", "flat"])
                - fmean(x["use"] for x in g)
                for g in groups
            ),
            comparisons=stats,
        )
    accepted = all(
        info[w]["switching"] >= 10
        and all(info[w]["comparisons"][k]["gain"] >= 0.005 for k in primary)
        for w in ("2", "6")
    )
    return dict(summary=dict(conditions=info, passed=accepted), records=z)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
