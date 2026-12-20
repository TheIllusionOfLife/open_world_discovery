"""Hidden binary laws v1. A query reveals one outcome, four others are scored."""

import json
from random import Random
from statistics import mean
from itertools import product

FAMILIES = ("circuit", "cell", "threshold")


def cell(rule, x):
    bits = [(x >> i) & 1 for i in range(5)]
    for _ in range(2):
        bits = [
            (rule >> (4 * bits[i - 1] + 2 * bits[i] + bits[(i + 1) % 5])) & 1
            for i in range(5)
        ]
    return bits[0]


def evaluate(f, k, x):
    if f == "cell":
        return cell(k, x)
    bits = [(x >> i) & 1 for i in range(5)]
    if f == "threshold":
        return int(sum(w * (2 * b - 1) for w, b in zip(k, bits, strict=True)) > 0)
    i, j, h, b = k
    return (bits[i] & bits[j]) ^ bits[h] ^ b


def lab(f, seed, *, min_gap=0.12):
    rng = Random(f"laws/v1/{f}/{seed}")
    if f not in FAMILIES:
        raise ValueError(f)
    for _ in range(200):
        xs = rng.sample(range(32), 7)
        if f == "cell":
            pool = range(256)
        elif f == "threshold":
            pool = list(product([-1, 1], repeat=5))
        else:
            pool = [
                (i, j, h, b)
                for i, j, h, b in product(range(5), range(5), range(5), range(2))
                if i < j and h not in (i, j)
            ]
        rows = []
        for k in rng.sample(pool, len(pool)):
            y = "".join(str(evaluate(f, k, x)) for x in xs)
            if y not in rows:
                rows.append(y)
            if len(rows) == 6:
                break
        if len(rows) == 6 and max(values(rows)) - min(values(rows)) >= min_gap:
            return rows
    raise RuntimeError("no discriminating lab")


def forecast(rows, j, y):
    keep = [r for r in rows if j is None or int(r[j]) == y]
    return "".join(
        str(int(2 * sum(int(r[k]) for r in keep) > len(keep))) for k in range(3, 7)
    )


def value(rows, j):
    plan = [forecast(rows, j, y) for y in range(2)]
    return mean(
        int(a == b)
        for r in rows
        for a, b in zip(plan[0 if j is None else int(r[j])], r[3:], strict=True)
    )


def values(rows):
    return [value(rows, j) for j in range(3)]


def balance(rows, j):
    return -abs(sum(int(r[j]) for r in rows) - len(rows) / 2)


def panel(f):
    out = []
    for i in range(80):
        r = lab(f, f"dev/{i}")
        v = values(r)
        a = max(range(3), key=lambda j: balance(r, j))
        out.append(
            dict(
                before=value(r, None),
                uniform=mean(v),
                split=v[a],
                oracle=max(v),
                gap=max(v) - v[a],
            )
        )
    return {k: mean(x[k] for x in out) for k in out[0]}


if __name__ == "__main__":
    print(json.dumps({f: panel(f) for f in FAMILIES}, indent=2))
