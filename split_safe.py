import json
from split_outside import panels, pools, X, f, avg
from itertools import product
from functools import cache
from statistics import mean


def designs(p, mode):
    masks = {}
    for x in X:
        masks.setdefault(tuple(f(h, x) for h in p), x)
    out = {}
    for u, v, w in product(masks, repeat=3):
        if mode == "single" and (any(v) or any(w)):
            continue
        if mode == "fixed" and v != w:
            continue
        buckets = {}
        for j, h in enumerate(p):
            buckets.setdefault((u[j], (v, w)[u[j]][j]), []).append(h)
        g = tuple(sorted(tuple(t) for t in buckets.values()))
        out.setdefault(g, [masks[t] for t in (u, v, w)])
    return out


@cache
def leaf(g, tie):
    table = [[f(h, x) for x in X] for h in g]
    pred = [int(2 * sum(c) + tie > len(g)) for c in zip(*table)]
    return [mean(a != b for a, b in zip(row, pred)) for row in table]


def risks(g, tie):
    z = [(len(h), e) for b in g for h, e in zip(b, leaf(b, tie))]
    return tuple(mean(e for n, e in z if n == k) for k in [2, 3])


def run():
    rows = []
    for h, o, *_ in panels():
        p = sum(pools(o), [])
        for m in ("single", "fixed", "adaptive"):
            ds = designs(p, m)
            for t in (0, 1):
                base = risks((tuple(p),), t)
                opts = [(sum(z), z, q) for g, q in ds.items() if (z := risks(g, t))]
                safe = [v for v in opts if all(x <= y for x, y in zip(v[1], base))]
                rows.append(
                    dict(
                        h=h,
                        t=t,
                        m=m,
                        n=len(ds),
                        safe_count=len(safe),
                        base=base,
                        best=min(opts)[1:],
                        safe=min(safe)[1:],
                    )
                )

    def stats(rs):
        return dict(
            base=rs[0]["base"],
            partitions=rs[0]["n"],
            passed=sum(r["base"][0] - r["safe"][0][0] >= 0.03 for r in rs),
            **{
                k: [avg(r[k][0][j] for r in rs) for j in (0, 1)]
                for k in ("best", "safe")
            },
        )

    return dict(
        metrics={
            str(t) + m: stats([r for r in rows if r["m"] == m and r["t"] == t])
            for t in (0, 1)
            for m in ("single", "fixed", "adaptive")
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
