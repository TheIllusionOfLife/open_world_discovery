"""Transfer a six-number description of what matters for measurement selection."""

import csv
from collections import defaultdict
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import json
from pathlib import Path
from random import Random
from statistics import correlation, fmean
import sys
from zipfile import ZipFile

from air_lessons import ARCHIVE
from plant_cases import ROOT, BASE, TEST, distances

FIELDS = "TEMP DEWP WSPM PM10 NO2 SO2 O3 CO".split()


def extract(path, dev=False):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("archive changed")
    with ZipFile(BytesIO(raw)) as z:
        inner = z.read("PRSA2017_Data_20130301-20170228.zip")
    with ZipFile(BytesIO(inner)) as z:
        names = sorted(k for k in z.namelist() if k.endswith(".csv"))
        for i, k in enumerate(names):
            if dev and i >= 6:
                break
            with z.open(k) as f:
                for r in csv.DictReader(TextIOWrapper(f)):
                    m = (int(r["year"]) - 2013) * 12 + int(r["month"]) - 3
                    if (
                        (m < 12 if i < 6 else 12 <= m < 36)
                        and int(r["hour"]) in [1, 7, 14, 19]
                        and all(r[j] != "NA" for j in FIELDS)
                    ):
                        yield ",".join(
                            [
                                r["station"],
                                str(m),
                                r["day"],
                                r["hour"],
                                *[r[j] for j in FIELDS],
                            ]
                        )


def parse(lines):
    data = defaultdict(dict)
    for s, m, d, h, *r in csv.reader(lines):
        if (int(d), int(h)) in data[s, int(m)]:
            raise ValueError("duplicate hour")
        data[s, int(m)][int(d), int(h)] = tuple(map(float, r))
    return {k: [v[i] for i in sorted(v)] for k, v in data.items()}


def weights(rows, t):
    y = [r[6 + t] for r in rows]
    return [
        round(
            0.05
            + (correlation(x, y) ** 2 if len(set(x)) > 1 and len(set(y)) > 1 else 0),
            10,
        )
        for x in zip(*(r[:6] for r in rows), strict=True)
    ]


def donor(data):
    sites = sorted({s for s, _ in data})
    source = [
        v for (s, _), v in sorted(data.items()) if s in sites[:4] and len(v) >= 45
    ]
    return [
        [
            round(fmean(z), 10)
            for z in zip(*(weights(rows, t) for rows in source), strict=True)
        ]
        for t in range(2)
    ]


def panels(data, dev):
    sites = sorted({s for s, _ in data})
    for (s, m), rows in sorted(data.items()):
        if s not in (sites[4:6] if dev else sites[6:]):
            continue
        x = rows.copy()
        Random(f"relevance/{s}/{m}").shuffle(x)
        for i in range(min(2, len(x) // 45)):
            yield s, m, i, x[45 * i : 45 * i + 45]


def policy(features, w):
    cols = list(zip(*features[:21], strict=True))
    spans = [max(c) - min(c) or 1 for c in cols]

    def gap(a, b):
        return round(
            sum(
                v * ((x - y) / r) ** 2
                for v, x, y, r in zip(w, a, b, spans, strict=True)
            )
            ** 0.5,
            10,
        )

    d = [[gap(features[i], x) for x in features[:21]] for i in TEST]
    g = [min(row[:12]) for row in d]
    chosen = []
    for _ in range(3):
        j = max(
            (k for k in range(12, 21) if k not in chosen),
            key=lambda k: round(
                sum(max(0, v - r[k]) for v, r in zip(g, d, strict=True)), 10
            ),
        )
        chosen.append(j)
        g = [min(v, r[j]) for v, r in zip(g, d, strict=True)]
    return sorted(chosen)


def score(rows, t, w):
    x = [r[:6] for r in rows]
    y = [r[6 + t] for r in rows]
    actions = {
        k: policy(x, v)
        for k, v in dict(
            peer=w[t],
            other=w[1 - t],
            mean=[(a + b) / 2 for a, b in zip(*w, strict=True)],
            solo=[1] * 6,
            local=weights(rows[:12], t),
        ).items()
    }
    d = distances([(*r, 0) for r in x])

    def loss(ids):
        return fmean(
            abs(
                y[i] - fmean(y[j] for j in sorted(BASE + ids, key=d[i].__getitem__)[:3])
            )
            for i in TEST
        )

    base = loss([])
    return dict(
        actions=actions,
        base=base,
        loss={k: round(100 * loss(v) / base, 8) for k, v in actions.items()},
    )


KEYS = ["other", "mean", "solo", "local"]


def load():
    p = ROOT / "weight_hours.csv"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "e160181c08902a62d25288985e5b4445fab4c36ac9c722229324782687531f2d"
    ):
        raise ValueError("wrong site file")
    return parse(p.read_text().splitlines())


def retain(gains, fractions):
    return min(fractions) >= 0.25 and all(
        min(pair) > 0 and fmean(pair) >= 0.25 for pair in zip(*gains, strict=True)
    )


def run():
    data = load()
    w = donor(data)
    groups = defaultdict(list)
    for s, m, i, rows in panels(data, False):
        groups[m].append(
            dict(site=s, block=i, tasks=[score(rows, t, w) for t in range(2)])
        )
    if sorted(groups) != list(range(12, 36)):
        raise ValueError("empty month")
    months = []
    for m, p in sorted(groups.items()):
        gains = []
        oracle = []
        for t in range(2):
            v = [x["tasks"][t]["loss"] for x in p]
            diffs = [[r[k] - r["peer"] for r in v] for k in KEYS]
            gains.append([fmean(g) for g in diffs])
            oracle.append([fmean(max(0, x) for x in g) for g in diffs])
        months.append(dict(month=m, gains=gains, oracle=oracle, panels=p))

    def agg(name):
        return [
            [fmean(z[name][t][k] for z in months) for k in range(len(KEYS))]
            for t in range(2)
        ]

    gains = agg("gains")
    total = sum(map(len, groups.values()))
    changes = [
        [
            sum(
                r["tasks"][t]["actions"]["peer"] != r["tasks"][t]["actions"][k]
                for p in groups.values()
                for r in p
            )
            for k in KEYS
        ]
        for t in range(2)
    ]
    passed = retain(gains, [v[0] / total for v in changes])
    values = [[fmean(v) for v in zip(*m["gains"], strict=True)] for m in months]
    rng = Random(38105)
    draws = [
        [fmean(v) for v in zip(*rng.choices(values, k=24), strict=True)]
        for _ in range(5000)
    ]
    ci = [[sorted(c)[124], sorted(c)[4874]] for c in zip(*draws, strict=True)]
    summary = dict(
        weights=w,
        panels=total,
        tasks=["O3", "CO"],
        comparisons=KEYS,
        changed=changes,
        by_task=gains,
        oracle=agg("oracle"),
        pooled=[fmean(v) for v in zip(*values, strict=True)],
        ci=ci,
        passed=passed,
    )
    return dict(summary=summary, months=months)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
