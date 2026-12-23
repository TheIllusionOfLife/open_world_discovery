from collections import defaultdict
from itertools import product
from functools import cache
from math import comb, prod
import json
from transfer_exposure import data, report, publish, utility, interval


def counts(rows):
    return tuple(tuple(rows.count((j, y)) for j in range(3)) for y in (1, 0))


def samples(n, k):
    for a in range(min(k, n[0]) + 1):
        for b in range(min(k - a, n[1]) + 1):
            c = k - a - b
            if c <= n[2]:
                yield (
                    (a, b, c),
                    comb(n[0], a) * comb(n[1], b) * comb(n[2], c) / comb(sum(n), k),
                )


@cache
def distribution(g, f):
    n = [20 if j == f else 2 for j in range(3)]
    q = [0.85 if j == g else 0.55 for j in range(3)]
    out = defaultdict(float)
    for wins in product(*(range(x + 1) for x in n)):
        mass = prod(
            comb(m, w) * p**w * (1 - p) ** (m - w) for m, w, p in zip(n, wins, q)
        )
        if sum(wins) >= 12:
            for v, u in samples(wins, 12):
                out[v, (0, 0, 0)] += mass * u
        else:
            for v, u in samples([m - w for m, w in zip(n, wins)], 12 - sum(wins)):
                out[wins, v] += mass * u
    return dict(out)


def posterior(a, s, f):
    scores = []
    for g in range(3):
        p = prod(
            (0.85 if j == g else 0.55) if y else (0.15 if j == g else 0.45)
            for j, y in a
        )
        scores.append(
            p
            * sum(
                distribution(g, k).get(s, 0) for k in (range(3) if f is None else [f])
            )
        )
    return [x / sum(scores) for x in scores]


def value(q, ps):
    vals = [p for p, s in zip(q, ps) if max(ps) - s < 1e-10]
    return sum(vals) / len(vals)


def study(i):
    q, f, a, b, c = data(i, "denominator")
    p = publish(c)
    s = counts(p)
    return dict(
        naive=utility(q, a + p),
        omit=utility(q, a),
        solo=utility(q, a + b),
        known=value(q, posterior(a, s, f)),
        hidden=value(q, posterior(a, s, None)),
    )


if __name__ == "__main__":
    rows = [study(i) for i in range(4096)]
    print(
        json.dumps(
            dict(
                accuracy=report(rows),
                gain95=interval([r["known"] - r["hidden"] for r in rows]),
            ),
            indent=2,
        )
    )
