"""Rationed verification of outside experience from the first day onward."""

import json
from pathlib import Path
import sys
from plant_cases import ROOT
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from statistics import fmean
from math import log1p
from zipfile import ZipFile
import load_contrast as lc
from random import Random


def extract(path, dev=False):
    if sha256(path.read_bytes()).hexdigest() != lc.SHA:
        raise ValueError("wrong data")
    start = date(2014, 10, 6)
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
            if h not in (4, 18) and (h % 2 == 0):
                continue
            fields = line.strip().replace(b",", b".").split(b";")
            for i in range(1, 371):
                if i % 10 == 2 or (not dev and i % 10 >= 3):
                    rows[i, day].append(round(log1p(float(fields[i])), 8))
    for (i, day), r in sorted(rows.items()):
        assert len(r) == 14
        yield ",".join(map(str, [i, day, *r]))


def estimate(h, u):
    d = round(u[18] - u[4], 8)
    votes = [abs(round(c - a - d, 8)) < abs(round(c - a, 8)) for a, c in h[-4:]]
    yes = (
        not votes
        or 2 * sum(votes) > len(votes)
        or (2 * sum(votes) == len(votes) and votes[-1])
    )
    return yes, (fmean(abs(c - a - yes * d) for a, c in h[-4:]) if h else None)


def outcome(x, u, prior, observe):
    if observe:
        y = [None] * 24
        for i, v in zip(
            [1, 3, 4, 5, 7, 9, 11, 13, 15, 17, 18, 19, 21, 23], x, strict=True
        ):
            y[i] = v
        return lc.loss(y, u, (4, 18))["use"]
    return fmean(
        abs(t - (x[2] + prior * (u[j] - u[4])))
        for j, t in zip(
            [1, 3, 4, 5, 7, 9, 11, 13, 15, 17, 18, 19, 21, 23], x, strict=True
        )
        if j % 2
    )


def allocate(order, t, h, u, k):
    n = len(order)
    q = n // 4
    if k == "rotate":
        return [order[(t * q + j) % n] for j in range(q)]
    if k == "arbitrary" and t >= 5:
        return order[:q]
    if k == "fixed" and t > 4:
        h = {i: a[:1] for i, a in h.items()}

    def risk(i):
        _, v = estimate(h[i], u)
        return -round(v, 8) if v is not None else float("-inf")

    return sorted(order, key=risk)[:q]


def sim(days, u, wd, k, seed=0):
    order = sorted(days[0])
    Random(f"visit/{wd}/{seed}").shuffle(order)
    h = {i: [] for i in order}
    records = []
    frozen = None
    for t, x in enumerate(days):
        if k == "fifth" and t == 5:
            frozen = allocate(order, t, h, u, k)
        chosen = frozen if frozen is not None else allocate(order, t, h, u, k)
        selected = set(chosen)
        losses = [
            outcome(x[i], u, estimate(h[i], u)[0], i in selected) for i in sorted(order)
        ]
        score = fmean(losses)
        for i in chosen:
            h[i].append((x[i][2], x[i][10]))
        records.append(dict(ids=chosen, loss=score, individual=losses))
    return records


def split(data, dev, wd):
    days = defaultdict(dict)
    for (i, day), x in data.items():
        if (i % 10 == 2) == dev and date.fromisoformat(day).weekday() == wd:
            days[day][i] = x
    return [days[d] for d in sorted(days)]


ARMS = ["adapt", "rotate", "arbitrary", "fixed", "fifth"]


def load():
    p = ROOT / "sparse_hours.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "9b19816f722cc8ffdef6cd02a6e6bc25dca10bffd57eb7afdbe7ef72c0b7d0fe"
    ):
        raise ValueError("bad data")
    return lc.parse(p.read_text().splitlines())


def passes(pair, pooled):
    return min(pair) > 0 and fmean(pair) >= 0.005 and sum(v > 0 for v in pooled) >= 12


def trial(d, u, wd, seed):
    stories = {k: sim(d, u, wd, k, seed) for k in ARMS}
    out = {}
    for k, story in stories.items():
        ids = [x["ids"] for x in story]
        if not all(len(set(v)) == 64 for v in ids):
            raise ValueError("budget")
        late = len(set().union(*ids[5:]))
        per = [fmean(x) for x in zip(*(r["individual"] for r in story), strict=True)]
        if k == "adapt":
            reference = per
        out[k] = dict(
            loss=fmean(per),
            late=fmean(r["loss"] for r in story[5:]),
            tail=fmean(sorted(per)[-26:]),
            coverage=late,
            excluded=len(per) - late,
            wins_vs_active=sum(
                round(x - y, 12) < 0 for x, y in zip(per, reference, strict=True)
            ),
            difference=fmean(
                len(set(x) ^ set(y["ids"]))
                for x, y in zip(ids[5:], stories["adapt"][5:], strict=True)
            ),
            schedule=ids,
            daily=[r["loss"] for r in story],
        )
    return out


def run():
    data = load()
    old = lc.load()
    records = []
    for wd in (2, 6):
        d = split(data, False, wd)
        if len(d) != 12 or any(len(x) != 259 for x in d):
            raise ValueError("missing days")
        u = lc.shape(old, wd)
        records.append([trial(d, u, wd, i) for i in range(16)])
    summary = {}
    for k in ARMS:
        gains = [[r[k]["loss"] - r["adapt"]["loss"] for r in g] for g in records]
        seed_gains = [fmean(v) for v in zip(*gains, strict=True)]
        pair = list(map(fmean, gains))
        averages = {
            key: fmean(r[k][key] for g in records for r in g)
            for key in (
                "loss",
                "tail",
                "difference",
                "coverage",
                "excluded",
                "late",
                "wins_vs_active",
            )
        }
        if k == "adapt":
            summary[k] = averages
            continue
        summary[k] = dict(
            **averages,
            gains=pair,
            mean_gain=fmean(pair),
            seeds=sum(x > 0 for x in seed_gains),
            span=[min(seed_gains), max(seed_gains)],
            passed=passes(pair, seed_gains),
        )
    primary = all(summary[k]["passed"] for k in ARMS[1:3])
    continuing = primary and all(
        summary[k]["passed"] and summary[k]["difference"] >= 5 for k in ARMS[3:]
    )
    return dict(
        summary=dict(
            primary=primary,
            continuing=continuing,
            gain_definition="comparator MAE minus adapt MAE; positive favors adapt",
            arms=summary,
        ),
        records=records,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), separators=(",", ":")))
