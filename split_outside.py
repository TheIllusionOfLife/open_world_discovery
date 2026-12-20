import json
from itertools import combinations
from statistics import mean
from functools import cache
from split_rewire import panels, point
from split_pair import L, X, read, compat, decode, avg, f

TRI = ["".join(v) for v in combinations(L, 3)]


def pools(o):
    return compat(o), compat(o, TRI)


def predict(a, x):
    return int(2 * sum(f(h, x) for h in a) > len(a))


@cache
def err(a, h):
    return mean(predict(a, x) != f(h, x) for x in X)


def loss(a, h, q):
    remain = [v for v in a if q is None or f(v, q) == f(h, q)]
    return err(tuple(remain or a), h), not remain


def risk(a, truth, q):
    return mean(loss(a, h, q)[0] for h in truth)


def best(a):
    return min(X, key=lambda x: risk(a, a, x))


def methods(a, t):
    z = decode(t)
    return dict(
        none=[None],
        uniform=X,
        manual=[z[1] if z else None],
        auto=[point(z[0]) if z else None],
        optimal=[best(a)],
    )


def run():
    rs = []
    replies = [r for r in read("rewire")["records"] if r["a"] == "both"]
    for (h, o, *_), r in zip(panels(), replies, strict=True):
        assert h == r["h"] and o == r["obs"]
        a, b = pools(o)
        for m, qs in methods(a, r["t"]).items():
            for key, p in (("pair", a), ("triple", b)):
                z = [loss(a, v, q) for v in p for q in qs]
                rs.append(
                    dict(
                        h=h,
                        m=m,
                        key=key,
                        queries=qs,
                        loss=avg(u for u, _ in z),
                        empty=avg(e for _, e in z),
                    )
                )
    return dict(
        metrics={
            k: {
                m: [
                    avg(r[v] for r in rs if r["key"] == k and r["m"] == m)
                    for v in ("loss", "empty")
                ]
                for m in methods(a, r["t"])
            }
            for k in ("pair", "triple")
        },
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
