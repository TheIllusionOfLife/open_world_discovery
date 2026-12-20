import json
from itertools import combinations
from split_pair import f, X, read, compat
from split_ledger import worlds


def rich(ps):
    return len({tuple(f(p, x) for x in X) for p in ps})


def hist(n, g):
    h = [0] * 3
    for i, j in combinations(range(n), 2):
        h[int(i < g) + int(j < g)] += 1
    return h


def conv(a, b):
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            r[i + j] += x * y
    return r


def tail(a, b, d):
    return sum(
        x * y for i, x in enumerate(a) for j, y in enumerate(b) if i - j >= d
    ) / (sum(a) * sum(b))


def run():
    data = read("menu")["records"]
    obs = dict(worlds())
    m = {}
    for a in ("blank", "true", "false"):
        h = [1]
        seen = []
        expected = 0
        for r in data:
            if r["a"] != a:
                continue
            u, v = r["pair"]
            assert u and v and u != v and not r["ban"]
            good = set(compat(obs[r["h"]])) - {r["h"]} - set(r["b"])
            z = hist(9 - len(r["b"]), len(good))
            expected += 1 - z[0] / sum(z)
            h = conv(h, z)
            seen.append(rich(set(r["pair"]) & good))
        m[a] = dict(
            h=h,
            expect=sum(i * v for i, v in enumerate(h)) / sum(h),
            count=sum(seen),
            hit=sum(x > 0 for x in seen),
            hit_expected=round(expected, 5),
            seen=seen,
        )
    t, b = m["true"], m["false"]
    return dict(
        metrics={a: {k: v for k, v in r.items() if k != "h"} for a, r in m.items()},
        tail=tail(t["h"], b["h"], t["count"] - b["count"]),
        distributions={a: r["h"] for a, r in m.items()},
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
