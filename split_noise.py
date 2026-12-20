import json
from split_outside import pools, X, f, avg, err
from split_pair import read
from functools import cache


def weights(p, c):
    return [1 - p, 0, 0, p] if c else [(1 - p) ** 2, p * (1 - p), p * (1 - p), p * p]


def code(h, qs):
    return f(h, qs[0]) + 2 * f(h, qs[1])


@cache
def posterior(a, qs, w, r):
    z = [w[code(v, qs) ^ r] for v in a]
    if not sum(z):
        z = [1] * len(a)
    return [int(sum(t * f(v, x) for v, t in zip(a, z)) > sum(z) / 2 + 1e-12) for x in X]


def evaluate(a, h, qs, p, c):
    w = weights(p, c)
    e = [0, 0, 0]
    for m, t in enumerate(w):
        if not t:
            continue
        r = code(h, qs) ^ m
        g = [v for v in a if code(v, qs) == r]
        pred = posterior(tuple(a), tuple(qs), tuple(w), r)
        e[0] += t * err(tuple(g or a), h)
        e[1] += t * sum(f(h, x) != y for x, y in zip(X, pred)) / len(X)
        e[2] += t * (not g)
    return e


def run():
    from split_rewire import panels, L

    plans = {
        r["h"]: r["safe"][1][:2]
        for r in read("safe")["records"]
        if not r["t"] and r["m"] == "fixed"
    }
    rows = []
    for h, o, _, c in panels():
        a = sum(pools(o), [])
        for v in a + [L.replace(c, "")]:
            for p in (0, 0.1, 0.25):
                for shared in (False, True):
                    rows.append(
                        dict(
                            h=h,
                            v=v,
                            p=p,
                            shared=shared,
                            base=err(tuple(a), v),
                            loss=evaluate(a, v, plans[h], p, shared),
                        )
                    )

    def stats(rs):
        return [avg(r["base"] for r in rs), *map(avg, zip(*(r["loss"] for r in rs)))]

    return dict(
        metrics={
            f"{p}/{c}": {
                k: stats(
                    [
                        r
                        for r in rows
                        if r["shared"] == c and r["p"] == p and len(r["v"]) == k
                    ]
                )
                for k in (2, 3, 4)
            }
            for p in (0, 0.1, 0.25)
            for c in (False, True)
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
