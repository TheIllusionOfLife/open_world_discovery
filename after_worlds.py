import json
from itertools import product
from statistics import mean
from random import Random


def worlds(split, i):
    r = Random(f"after/{split}/{i}")
    a, b = [], []
    u, v = r.randint(3, 4), r.randint(6, 7)
    for flag, x, z in product(range(2), repeat=3):
        w = v if flag == 0 else u
        # flag selects AB or BA; their failure bits are independent.
        a.append(((flag, x, z), (x, z)[flag], w))
        # x, y and z vote. A parity sensor misreports once in ten.
        y = x ^ flag
        for error, m in enumerate((9, 1)):
            b.append(((flag ^ error, x, z), int(x + y + z >= 2), w * m))
    return a, b


def score(rows, tree):
    a, b, c = tree
    buckets = {}
    for obs, y, w in rows:
        first = obs[a] if a is not None else None
        j = c if first else b
        key = first, obs[j] if j is not None else None
        buckets.setdefault(key, [0, 0])[y] += w
    return sum(max(s) for s in buckets.values()) / sum(r[2] for r in rows)


def plans():
    return [p for p in product(range(3), repeat=3) if p[0] not in p[1:]]


def bench(rows):
    s = {p: score(rows, p) for p in plans()}

    def simple(fn):
        d = [fn(i) for i in range(3)]
        return mean(
            max(v for p, v in s.items() if p[0] == i)
            for i, t in enumerate(d)
            if t == max(d)
        )

    return dict(
        adaptive=max(s.values()),
        fixed=max(v for p, v in s.items() if p[1] == p[2]),
        random=mean(v for p, v in s.items() if p[1] == p[2]),
        balance=simple(lambda i: -abs(sum((2 * x[i] - 1) * w for x, _, w in rows))),
        greedy=simple(lambda i: score(rows, (i, None, None))),
    )


def run():
    out = {}
    for j, k in enumerate(("order", "vote")):
        m = [bench(worlds("dev", i)[j]) for i in range(24)]
        a = {key: mean(x[key] for x in m) for key in m[0]}
        out[k] = a | dict(
            passed=all(
                a["adaptive"] - a[key] >= cut
                for key, cut in [("fixed", 0.05), ("balance", 0.03), ("greedy", 0.03)]
            )
        )
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
