from itertools import combinations
from functools import cache
from lens_miss import report, OPERATOR
from lens_world import rows, errors
from lens_reset import trial
from relay import main

MECHANIC = "As the mechanic I changed one setting per pair: compare rows one and two, then three and four."


@cache
def edges(x):
    return [
        (a, b)
        for a, b in combinations(range(len(x)), 2)
        if sum(u != v for u, v in zip(x[a], x[b], strict=True)) == 1
    ]


def select(x, e):
    ids = []
    for a, b in sorted(edges(tuple(x)), key=lambda p: -abs(e[p[0]] - e[p[1]])):
        if a not in ids and b not in ids:
            ids.extend([a, b])
        if len(ids) == 4:
            return ids
    raise ValueError("no distinct pairs")


def choose(t):
    i = t["i"]
    return select(rows(i, 1), errors(i, t["best"]))


def voices(s, fn, voices):
    results = {
        a: trial(s, a, lambda t, v=v: report(t, fn(t), v)) for a, v in voices.items()
    }
    return dict(
        metrics={a: r["gain"] for a, r in results.items()},
        groups={a: r["states"] for a, r in results.items()},
    )


def run(s):
    return voices(s, choose, {"operator": OPERATOR, "mechanic": MECHANIC})


if __name__ == "__main__":
    main(run)
