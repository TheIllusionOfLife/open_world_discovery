"""Choose one diagnostic band and transfer residual shapes between airfoils."""

from itertools import combinations
from random import Random
import json
from collections import defaultdict
from hashlib import sha256
from statistics import fmean
from math import log, dist
from plant_cases import ROOT

F = (630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000)
Q = (2, 4, 6, 8)
TEST = (1, 3, 5, 7)


def read():
    p = ROOT / "pulse_air.txt"
    if (
        sha256(p.read_bytes()).hexdigest()
        != "0aeabfa685696dd9657061fbdc38ce19db00f93cd37dfba01738b606c8285925"
    ):
        raise ValueError("data changed")
    d = defaultdict(dict)
    for row in p.read_text().splitlines():
        hz, *k, y = map(float, row.split())
        if hz in d[tuple(k)]:
            raise ValueError("duplicate")
        d[tuple(k)][hz] = y
    return {k: [r[j] for j in F] for k, r in sorted(d.items()) if set(F) <= set(r)}


def interp(y, i, ids):
    a = max(k for k in ids if k <= i)
    b = min(k for k in ids if k >= i)
    if a == b:
        return y[i]
    return y[a] + (y[b] - y[a]) * log(F[i] / F[a]) / log(F[b] / F[a])


def width(y):
    return round(y[9] - y[0], 6)


def residual(y, q):
    return y[q] - interp(y, q, (0, 9))


def shortlist(x, bank):
    return sorted(bank, key=lambda k: round(abs(width(x) - width(bank[k])), 8))[:6]


def choose(x, bank):
    subset = shortlist(x, bank)

    def variance(q):
        v = [residual(bank[j], q) for j in subset]
        center = fmean(v)
        return round(fmean((z - center) ** 2 for z in v), 10)

    return max(Q, key=variance)


def assess(key, x, bank, q):
    ids = (0, q, 9)
    near = shortlist(x, bank)
    picked = sorted(
        near, key=lambda j: round(abs(residual(x, q) - residual(bank[j], q)), 10)
    )[:3]
    spans = [max(c) - min(c) or 1 for c in zip(*bank)]

    def radius(j):
        return round(
            dist([(u - v) / s for u, v, s in zip(key, j, spans, strict=True)], [0] * 4),
            10,
        )

    by_desc = sorted(bank, key=radius)[:3]

    def mae(keys):
        def predict(i):
            bias = (
                fmean(bank[k][i] - interp(bank[k], i, ids) for k in keys) if keys else 0
            )
            return interp(x, i, ids) + bias

        return fmean(abs(x[i] - predict(i)) for i in TEST)

    return dict(
        ids=[list(k) for k in picked],
        loss=dict(
            ours=mae(picked),
            solo=mae([]),
            mean=mae(bank),
            prior=mae(near),
            desc=mae(by_desc),
            oracle=min(mae(c) for c in combinations(near, 3)),
        ),
    )


CHORDS = (0.0254, 0.1016, 0.3048)


def bank(data):
    return {k: x for k, x in data.items() if k[1] in (0.1524, 0.2286)}


def run():
    data = read()
    library = bank(data)
    curves = []
    groups = defaultdict(lambda: defaultdict(list))
    for k, x in data.items():
        if k[1] not in CHORDS:
            continue
        q = choose(x, library)
        results = {t: assess(k, x, library, t) for t in Q}
        loss = results[q]["loss"]
        all_q = {str(t): r["loss"]["ours"] for t, r in results.items()}
        loss["uniform"] = fmean(all_q.values())
        item = dict(key=list(k), q=q, all_q=all_q, donors=results[q]["ids"], loss=loss)
        groups[k[1]][k[0]].append(item)
        curves.append(item)
    counts = []
    chord_summary = []
    for c in CHORDS:
        sample = [r for g in groups[c].values() for r in g]
        freq = [r["q"] for r in sample]
        counts.append([freq.count(t) for t in Q])
        for r in sample:
            r["loss"]["matched"] = fmean(r["all_q"][str(q)] for q in freq)
        chord_summary.append(
            {
                k: fmean(r["loss"][k] - r["loss"]["ours"] for r in sample)
                for k in sample[0]["loss"]
            }
        )
    primary = ["solo", "mean", "prior", "desc", "uniform"]
    keys = primary + ["matched"]
    rng = Random(38114)
    order = [list(groups[c].values()) for c in CHORDS]
    draws = []
    for _ in range(5000):
        picked = [
            r for pool in order for g in rng.choices(pool, k=len(pool)) for r in g
        ]
        draws.append(
            [fmean(r["loss"][k] - r["loss"]["ours"] for r in picked) for k in keys]
        )
    stats = {}
    for k, series in zip(keys, zip(*draws, strict=True), strict=True):
        v = [r["loss"][k] - r["loss"]["ours"] for r in curves]
        stats[k] = dict(
            gain=fmean(v),
            interval=[sorted(series)[124], sorted(series)[4874]],
            largest=max(v),
            room=fmean(r["loss"][k] - r["loss"]["oracle"] for r in curves),
        )
    passed = all(stats[k]["gain"] >= 0.05 for k in primary) and all(
        r[k] > 0 for k in ["solo", "mean"] for r in chord_summary
    )
    specific = (
        passed
        and stats["matched"]["gain"] >= 0.05
        and all(sum(i > 0 for i in c) >= 2 for c in counts)
    )
    return dict(
        summary=dict(
            passed=passed,
            specific=specific,
            loss={k: fmean(r["loss"][k] for r in curves) for k in curves[0]["loss"]},
            counts=counts,
            chord=chord_summary,
            stats=stats,
        ),
        curves=curves,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
