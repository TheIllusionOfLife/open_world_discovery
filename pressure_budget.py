"""Ration one additional level within each independent monthly batch."""

from collections import defaultdict
from heapq import nsmallest
import json
from math import sumprod
from pathlib import Path
from statistics import fmean
import sys
import pressure_note as n
import sounding_choice as x

SITES = ((72520, 2022, 2023), (72645, 2022, 2023))
PATH = x.ROOT / "igra_lakes.csv"
SHA = "b3fc0831376aa64b0ed22a486d7e587bc22eac27b55881fae3682d09ae19e688"
POLICIES = (
    "V5",
    "V4",
    "D",
    "gap",
    "slope",
    "large",
    "small",
    "uniform",
    "matched",
    "none",
)


def both(h):
    return fmean(
        abs(h[p] - x.line(p, a, b, h[a], h[b])) / 10
        for p, a, b in [(400, 300, 500), (250, 200, 300), (150, 100, 200)]
    )


def source(s):
    bank = x.library(s)
    return n.fit(bank), [
        (o, y, both(h), [h[p] for p in x.Q])
        for (_, o, y), (_, h) in zip(bank[0], s, strict=True)
    ]


def priorities(h, ref):
    note, src = ref
    obs = x.anchors(h)
    a, b, c, d = obs
    dist = [
        (a - i) ** 2 + (b - j) ** 2 + (c - k) ** 2 + (d - t) ** 2
        for (i, j, k, t), _, _, _ in src
    ]
    near = nsmallest(50, range(len(src)), key=dist.__getitem__)
    mu = [round(fmean(src[i][1][t] for i in near), 10) for t in range(2)]
    q = int(mu[0] > mu[1])
    reading = h[x.Q[q]]
    more = nsmallest(
        50, range(len(src)), key=lambda j: dist[j] + (reading - src[j][3][q]) ** 2
    )

    def value(ids):
        return fmean(src[j][1][q] - src[j][2] for j in ids)

    bend = abs(reading - x.line(x.Q[q], 100, 500, h[100], h[500])) / 10
    return q, dict(
        V5=value(more),
        V4=value(near),
        D=int(q != (sumprod(note, [10, *obs]) > 0)),
        gap=-abs(mu[0] - mu[1]),
        slope=int(q != x.slope(obs)),
        large=bend,
        small=-bend,
        uniform=0,
    )


def allocate(values, k):
    if k == 0:
        return [0] * len(values)
    a = [round(t, 10) for t in values]
    cutoff = sorted(a, reverse=True)[k - 1]
    prob = (k - sum(t > cutoff for t in a)) / a.count(cutoff)
    return [prob if t == cutoff else int(t > cutoff) for t in a]


def match(weights, actions):
    by_q = {
        q: fmean(v for v, i in zip(weights, actions, strict=True) if i == q)
        for q in set(actions)
    }
    return [by_q[i] for i in actions]


def batch(sample, ref):
    q, rank = zip(*(priorities(h, ref) for d, h in sample), strict=True)
    k = len(sample) // 7
    w = {key: allocate([r[key] for r in rank], k) for key in rank[0]}
    w["matched"] = match(w["V5"], q)
    w["none"] = [0] * len(q)
    # Open held outcomes only after operational allocations are fixed.
    single = [x.loss(h, x.Q[i]) for (_, h), i in zip(sample, q, strict=True)]
    extra = [both(h) for _, h in sample]
    saving = [a - b for a, b in zip(single, extra, strict=True)]
    w["oracle"] = allocate(saving, k)
    for j, (day, _) in enumerate(sample):
        weights = {key: v[j] for key, v in w.items()}
        yield dict(
            day=day,
            q=q[j],
            conflict=rank[j]["D"],
            priority=rank[j],
            weights=weights,
            saving=saving[j],
            loss={key: single[j] - p * saving[j] for key, p in weights.items()},
        )


def evaluate(sample, ref):
    groups = defaultdict(list)
    for day, h in sample:
        groups[day[:6]].append((day, h))
    rows = [r for g in groups.values() for r in batch(g, ref)]
    loss = x.mean_maps([r["loss"] for r in rows])
    gains = {k: {j: loss[j] - loss[k] for j in POLICIES if j != k} for k in ("V5", "D")}
    harm = {k: sum(r["weights"][k] for r in rows if r["saving"] < 0) for k in loss}
    return dict(
        n=len(rows),
        slots=sum(len(g) // 7 for g in groups.values()),
        conflicts=sum(r["conflict"] for r in rows),
        harm=harm,
        loss=loss,
        gain=gains["V5"],
        d_gain=gains["D"],
        reduction={k: loss["none"] - v for k, v in loss.items()},
        capacity={k: loss[k] - loss["oracle"] for k in POLICIES},
    ), rows


def gate(sites):
    return all(
        v >= (0.1 if k == "none" else 0.03) and min(r[k] for r in sites) > 0
        for k, v in x.mean_maps(sites).items()
    )


def run():
    ref = source(x.load()[0])
    sites, records = zip(
        *(evaluate(g, ref) for g in x.read(PATH, SHA, SITES)), strict=True
    )
    pooled = x.mean_maps([z["loss"] for z in sites])
    plus = [s["gain"] for s in sites]
    alt = [s["d_gain"] for s in sites]
    head = [s["capacity"] for s in sites]
    avail = pooled["uniform"] - pooled["oracle"]
    months = [x.blocks(g, "V5", plus[0]) for g in records]
    summary = dict(
        passed=gate(plus),
        prefer_d=gate(alt),
        headroom={
            k: gate([{j: t for j, t in r.items() if j != k} for r in head])
            for k in ("D", "V5")
        },
        loss=pooled,
        gain=x.mean_maps(plus),
        d_gain=x.mean_maps(alt),
        share=(pooled["uniform"] - pooled["V5"]) / avail if avail > 0 else None,
        ci=x.intervals(months, 38118, plus[0]),
    )
    return x.package(dict(summary=summary, site=sites, months=months, records=records))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        for args in SITES:
            for row in x.profiles(Path(sys.argv[2]), *args):
                print(row)
    else:
        print(json.dumps(run(), separators=(",", ":")))
