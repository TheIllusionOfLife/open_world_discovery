import json
from itertools import product
from collections import Counter
from dissent_ring import fault, report


def source(g, p):
    return [(q / 3, fault(j, n)) for j, q in ((0, p), (g, 1 - p)) for n in (1, 3, 5)]


def mass(w):
    return sum(a for a, x in w)


def finish(w):
    s = mass(w)
    return sum(
        min(v, s - v) for v in (sum(a for a, x in w if j in x) for j in range(12))
    )


def children(w, j, e):
    return [
        [(a * (1 - e if (j in x) == b else e), x) for a, x in w] for b in (False, True)
    ]


def probe(w, j, e, c):
    return (
        finish(w) if j < 0 else mass(w) * c + sum(finish(z) for z in children(w, j, e))
    )


def values(w, e, c):
    return [round(probe(w, j, e, c), 10) for j in range(-1, 12)]


def best(w, e, c):
    a = values(w, e, c)
    return min(a), a.index(min(a)) - 1


def branches(w, j, e, c):
    return [values(t, e, c) for t in children(w, j, e)]


def solve(g, p, e, c):
    w = source(g, p)
    static = [finish(w)]
    adaptive = [finish(w)]
    for j in range(12):
        u, v = branches(w, j, e, c)
        if j == 0:
            costs = [u, v]
            ways = [a.index(min(a)) - 1 for a in costs]
        static.append(c + min(x + y for x, y in zip(u, v, strict=True)))
        adaptive.append(c + min(u) + min(v))
    loss = dict(
        skip=finish(w), fixed=min(static), adaptive=min(adaptive), center=adaptive[1]
    )
    return dict(
        g=g,
        p=p,
        e=e,
        c=c,
        costs=costs,
        ways=ways,
        first=adaptive.index(min(adaptive)) - 1,
        loss={a: round(v, 8) for a, v in loss.items()},
        gain=round(min(static) - min(adaptive), 8),
    )


def run():
    rs = [
        solve(*args)
        for args in product(
            (2, 3, 4, 6), (0.55, 0.75, 0.9), (0.05, 0.2, 0.35), (0.05, 0.2, 0.5)
        )
    ]
    return dict(
        metrics=report(rs),
        useful=sum(r["gain"] >= 0.05 for r in rs),
        branches=[
            Counter(
                "stop" if r["ways"][i] < 0 else "repeat" if not r["ways"][i] else "move"
                for r in rs
            )
            for i in (0, 1)
        ],
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
