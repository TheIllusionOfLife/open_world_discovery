"""Choose one site-fixed measurement pair from an unlabeled pilot."""

from collections import Counter
from fractions import Fraction as F
from itertools import permutations
import json
from math import factorial, lcm
from statistics import mean

import cold_probe as c
from local_offset import pilot
from sounding_choice import ROOT, read

SITES = [72206, 72249, 72317, 72456, 72649, 72786, 70398, 70273]
SHA = "5ed413e25456fb8a40cf04da56a72199d569ac1cc470c41328e4ac337757c126"
SECOND = tuple(q for q in c.Q if q != 100)


def outcomes(book, h):
    i = book.encode(100, h[100])
    y = c.target(h)
    return i, {
        q: int(book.decoder[100, q, i, book.encode(q, h[q])] == y) for q in SECOND
    }


def donors(book):
    bins = [Counter() for _ in c.B]
    sizes = Counter()
    total = Counter()
    for rows in c.test_sites():
        for _, h in rows:
            i, z = outcomes(book, h)
            bins[i].update(z)
            sizes[i] += 1
            total.update(z)
    rates = [{q: F(bins[i][q], sizes[i]) for q in SECOND} for i in c.B]
    return rates, max(SECOND, key=total.__getitem__)


def pilot_bins(book, rows):
    counts = Counter(book.encode(100, h[100]) for _, h in pilot(rows))
    return [counts[i] for i in c.B]


def choose(hist, rates):
    def gain(q):
        return sum(n * v[q] for n, v in zip(hist, rates, strict=True))

    return max(SECOND, key=gain)


def score(book, rows):
    hits = Counter()
    paired = {q: [0, 0, 0] for q in SECOND}
    totals = Counter()
    for _, h in rows:
        _, z = outcomes(book, h)
        hits.update(z)
        for q in SECOND:
            paired[q][{1: 0, -1: 1, 0: 2}[z[q] - z[70]]] += 1
        x = {q: book.encode(q, h[q]) for q in c.Q}
        y = c.target(h)
        totals.update(
            {(q, r): int(book.decoder[q, r, x[q], x[r]] == y) for q, r in c.PAIRS}
        )
    return dict(
        n=len(rows),
        hits=hits,
        paired=paired,
        best=max(totals.values()),
        best_pair=max(c.PAIRS, key=totals.__getitem__),
    )


def assignment(matrix):
    n = len(matrix)
    scale = lcm(*(x.denominator for row in matrix for x in row))
    values = [[int(x * scale) for x in row] for row in matrix]
    actual = sum(row[i] for i, row in enumerate(values))
    count = sum(
        sum(row[j] for row, j in zip(values, p)) >= actual
        for p in permutations(range(n))
    )
    total = sum(map(sum, values))
    return dict(
        as_good=count,
        fraction=count / factorial(n),
        wrong=(total - actual) / (n * (n - 1) * scale),
        uniform=total / (n * n * scale),
    )


def run():
    book = c.fit(c.load()[0])
    rates, pooled = donors(book)
    data = read(ROOT / "site_pair.csv", SHA, [(s, 2024, 2025) for s in SITES])
    pilots = [[r for r in group if r[0][:4] == "2024"] for group in data]
    later = [[r for r in group if r[0][:4] == "2025"] for group in data]
    if min(map(len, pilots)) < 48 or min(map(len, later)) < 100:
        return dict(summary={"insufficient": True})
    hist = [pilot_bins(book, r) for r in pilots]
    choices = [choose(h, rates) for h in hist]
    mode = max(SECOND, key=choices.count)
    records = [score(book, r) for r in later]
    matrix = [[F(s["hits"][q], s["n"]) for q in choices] for s in records]
    perm = assignment(matrix)
    gap = []
    for i, (s, row) in enumerate(zip(records, matrix)):
        best = F(s["best"], s["n"])
        acc = {
            k: F(s["hits"][q], s["n"])
            for k, q in dict(default=70, pooled=pooled, mode=mode).items()
        }
        acc.update(
            matched=row[i],
            wrong=mean(row[:i] + row[i + 1 :]),
            oracle=F(max(s["hits"].values()), s["n"]),
            uniform=mean(row),
        )
        gap.append({k: best - a for k, a in acc.items()})
        s.update(
            site=SITES[i],
            pilot=hist[i],
            choice=choices[i],
            pilot_days=[d for d, _ in pilot(pilots[i])],
            regret={k: float(best - a) for k, a in acc.items()},
            net_per_pilot=(s["hits"][choices[i]] - s["hits"][70]) / 48,
        )
    avg = {k: mean(g[k] for g in gap) for k in gap[0]}
    gains = {k: z - avg["matched"] for k, z in avg.items()}
    omit = {
        k: [
            float(mean(g[k] - g["matched"] for j, g in enumerate(gap) if i != j))
            for i in range(len(SITES))
        ]
        for k in ("wrong", "default", "pooled")
    }
    passed = (
        min(gains["default"], gains["pooled"]) >= F(1, 200)
        and gains["wrong"] >= F(1, 100)
        and perm["fraction"] <= 0.25
    )
    return dict(
        summary=dict(
            n=sum(map(len, later)),
            choices=choices,
            pooled=pooled,
            mode=mode,
            regret={k: float(z) for k, z in avg.items()},
            gains={k: float(z) for k, z in gains.items()},
            assignment=perm,
            passed=passed,
        ),
        omit=omit,
        sites=records,
        rates=[{q: str(z) for q, z in v.items()} for v in rates],
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
