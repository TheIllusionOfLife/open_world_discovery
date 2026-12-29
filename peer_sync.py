"""Transfer a synchronized donor's proxy across a change of measurement interval."""

from collections import defaultdict
from statistics import mean
from itertools import combinations
from math import comb
from datetime import date, timedelta
from hashlib import sha256
import json
import csv
from pathlib import Path
from air_lessons import ARCHIVE, ZipFile, BytesIO, TextIOWrapper
from last_contact import ROOT

DATA = ROOT / "peer_sync.csv"


def schedule(i):
    return ((2, 8, 12, 20), 3) if i < 13 else ((0, 6, 12, 18), 4)


def signs(a, b):
    return "".join(
        "-"
        if "NA" in (u, v)
        else str(int(float(v) < float(u) if j == 1 else float(v) > float(u)))
        for j, (u, v) in enumerate(zip(a, b, strict=True))
    )


def extract(src, dst):
    raw = Path(src).read_bytes()
    if sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("UCI 501 archive")
    with ZipFile(BytesIO(raw)) as z:
        inner = z.read("PRSA2017_Data_20130301-20170228.zip")
    with ZipFile(BytesIO(inner)) as archive, Path(dst).open("x") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["month", "station", "windows"])
        for name in sorted(archive.namelist()):
            if not name.endswith(".csv"):
                continue
            site = Path(name).name.split("_")[2]
            readings = {}
            with archive.open(name) as file:
                for row in csv.DictReader(TextIOWrapper(file)):
                    d = date(*(int(row[k]) for k in ("year", "month", "day")))
                    key = (d, int(row["hour"]))
                    if key in readings or row["station"] != site:
                        raise ValueError(name)
                    readings[key] = [row[x] for x in ("CO", "O3", "NO2")]
            d = date(2013, 3, 1)
            blocks = defaultdict(list)
            while d < date(2017, 3, 1):
                i = (d.year - 2013) * 12 + d.month - 3
                starts, step = schedule(i)
                for h in starts:
                    blocks[i].append(signs(readings[d, h], readings[d, h + step]))
                d += timedelta(days=1)
            for i, x in blocks.items():
                w.writerow([i, site, " ".join(x)])


def load():
    if (
        sha256(DATA.read_bytes()).hexdigest()
        != "890aeb0eb95adc7bfd4c78665c068901c7fc6995c2c4b3907f5c56787991516c"
    ):
        raise ValueError("Unexpected pilot")
    v = [{} for i in range(48)]
    for r in csv.DictReader(DATA.read_text().splitlines()):
        v[int(r["month"])][r["station"]] = r["windows"].split()
    return v


def hits(seq):
    rows = [t for t in seq if "-" not in t]
    return sum(a == c for a, b, c in rows), sum(b == c for a, b, c in rows), len(rows)


def choose(v, s):
    score = {}
    overlaps = {}
    votes = {}
    zero = one = 0
    labels = {}
    for t, x in sorted(v.items()):
        if t == s:
            continue
        pairs = [
            (left[:2], r[:2])
            for left, r in zip(v[s], x, strict=True)
            if "-" not in left[:2] + r[:2]
        ]
        overlaps[t] = len(pairs)
        score[t] = (
            sum((a == c) + (b == d) for (a, b), (c, d) in pairs) / (2 * len(pairs))
            if pairs
            else 0
        )
        i, j, n = hits(x)
        votes[t] = int(j > i)
        zero += i
        one += j
        labels[t] = n
    near = max(score, key=score.get)
    far = min(score, key=score.get)
    acts = dict(
        near=votes[near],
        far=votes[far],
        single=mean(votes.values()),
        pool=int(one > zero),
        co=0,
        ozone=1,
    )
    return dict(
        near=near,
        far=far,
        similarity=score,
        actions=acts,
        overlaps=overlaps,
        votes=votes,
        labels=labels,
    )


def ranking(bits, diffs):
    ref = sum(x for a, x in zip(bits, diffs, strict=True) if a)
    wins = sum(sum(c) >= ref - 1e-12 for c in combinations(diffs, sum(bits)))
    return wins, comb(len(bits), sum(bits))


def passes(g, r):
    return (
        min(g["single"], g["pool"]) >= 0.002
        and min(g["co"], g["ozone"], g["far"]) > 0
        and r <= 0.2
    )


def run():
    v = load()
    train = {s: [x for m in v[:13] for x in m[s]] for s in v[0]}
    rows = []
    diffs = []
    bits = []
    for s, early in train.items():
        row = choose(train, s)
        blocks = [hits(m[s]) for m in v[13:]]
        if not any(n for a, b, n in blocks):
            return dict(summary=dict(passed=None, missing=s))
        base, oz = [mean(t[i] / t[2] for t in blocks if t[2]) for i in range(2)]
        diffs.append(oz - base)
        bits.append(row["actions"]["near"])
        scores = {k: base + p * (oz - base) for k, p in row["actions"].items()}
        scores["oracle"] = max(base, oz)
        rows.append(
            dict(
                site=s,
                blocks=blocks,
                unlabeled=sum("-" not in x[:2] for x in early),
                scores=scores,
                **row,
            )
        )
    num, den = ranking(bits, diffs)
    acc = {a: mean(r["scores"][a] for r in rows) for a in rows[0]["scores"]}
    gain = {}
    sensitivity = {}
    for a in acc:
        ds = [r["scores"]["near"] - r["scores"][a] for r in rows]
        gain[a] = mean(ds)
        sensitivity[a] = [
            sum(x > 0 for x in ds),
            sum(x < 0 for x in ds),
            min((sum(ds) - x) / 11 for x in ds),
            max((sum(ds) - x) / 11 for x in ds),
        ]
    n = min(min(x["overlaps"].values()) for x in rows)
    labels = [hits(x)[2] for x in train.values()]
    ok = min(n, min(labels)) >= 100 and 2 <= sum(bits) <= 10
    result = dict(
        passed=passes(gain, num / den) if ok else None,
        accuracy=acc,
        rank=[num, den],
        ozone=sum(bits),
        overlap=n,
        pilot=sum(x["unlabeled"] for x in rows),
        labels=sum(labels),
        months=sum(t[2] > 0 for x in rows for t in x["blocks"]),
        test=sum(t[2] for x in rows for t in x["blocks"]),
        sensitivity=sensitivity,
    )
    return dict(summary=result, sites=rows)


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
