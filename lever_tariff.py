import json
from functools import cache
from lever_space import (
    TABLES,
    TAPS as TAPS,
    EDGE as EDGE,
    VOTE as VOTE,
    marginal,
    world,
    means,
    DOMAINS,
)


@cache
def width(p):
    return sum(any(p[i] != p[i ^ j] for i in range(8)) for j in [1, 2, 4])


@cache
def conditional(t, p, e):
    return [
        sum(
            e**k * (1 - e) ** (3 - k)
            for j, b in enumerate(p)
            if b != a
            for k in [(i ^ j).bit_count()]
        )
        for i, a in enumerate(t)
    ]


def loss(m, t, p, e):
    return sum(v * x for v, x in zip(m, conditional(t, p, e), strict=True)) / sum(m)


def evaluate(w, t, e):
    m = marginal(w)
    v = {p: loss(m, t, p, e) for p in TABLES}
    a, b, c = [min(u for p, u in v.items() if width(p) <= j) for j in range(1, 4)]
    return dict(one=a, two=b, three=c, extra=max(a - b, (a - c) / 2), true=v[t])


def run():
    rows = {
        f"{k}/{e}": [evaluate(world("tariff", i), t, e) for i in range(32)]
        for k, t in DOMAINS.items()
        for e in (0, 0.05, 0.15)
    }
    return dict(metrics={k: means(v) for k, v in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
