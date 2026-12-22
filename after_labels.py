import json
from itertools import product
from functools import cache
from statistics import mean
from after_detect import distance
from after_outside import alter, MODES
from after_drift import drift
from after_samples import inputs, case, SPLIT
from after_worlds import plans, score

LEVELS = ("none", "one", "fixed", "adaptive", "known")


def models(r):
    rows = case(SPLIT, r["i"], r["j"])[0]
    a = r["first"]
    candidates = [alter(rows, a, m) for m in MODES] + [drift(rows, a, len(rows))]
    return [x for x in candidates if distance(x, rows) == 0]


def prob(rows, x):
    return sum(w * y for t, y, w in rows if t == x) / sum(
        w for t, y, w in rows if t == x
    )


def bounds(r):
    ms = models(r)
    trees = [p for p in plans() if p[0] == r["first"]]
    qs = list(product(range(2), repeat=3))
    probs = {x: [prob(m, x) for m in ms] for x in qs}

    # Every hypothesis has the same total mass. Keep branch probabilities
    # in the weights so summing child values integrates over both labels.
    @cache
    def value(weights):
        mass = sum(weights)
        if not mass:
            return 0
        mix = [(x, y, w * q) for q, m in zip(weights, ms) for x, y, w in m]
        return mass * max(score(mix, p) for p in trees)

    def split(weights, x):
        return [
            tuple(w * (p if y else 1 - p) for w, p in zip(weights, probs[x]))
            for y in (0, 1)
        ]

    def test(weights, x):
        return sum(map(value, split(weights, x)))

    prior = (1 / len(ms),) * len(ms)

    def children(x):
        return [[test(w, z) for z in qs if z != x] for w in split(prior, x)]

    tables = [children(x) for x in qs]
    return dict(
        n=len(ms),
        none=value(prior),
        one=max(test(prior, x) for x in qs),
        fixed=max(max(map(sum, zip(*t))) for t in tables),
        adaptive=max(sum(map(max, t)) for t in tables),
        known=mean(max(score(m, p) for p in trees) for m in ms),
    )


def run():
    rows = [dict(i=r["i"], j=r["j"], **bounds(r)) for r in inputs().values()]
    summary = [
        {k: mean(x[k] for x in rows if x["j"] == j) for k in LEVELS} for j in (0, 1)
    ]
    return dict(summary=summary, rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
