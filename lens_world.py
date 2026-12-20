from functools import cache
from hashlib import sha256
from itertools import product
from random import Random
import json
from shake_lab import feature, residual, rmse
from shake_plateau import ROOT

COLS = "csfw"
FAMILIES = ("product", "distance", "bend", "ratio")
SOURCE = range(12)
TARGET = range(12, 24)
FIELD = range(24, 32)
HASH = {
    "auto": "e3fa50c03e8d041bb99a62df5be5b1cbf6e4485112a9a004155510bca0601f3e",
    "wine": "7deb0cbeb3c35ca7fac4d0d201dd11526143c54c21628773e4ac96aa43715ae5",
}


def domain(i):
    if not 0 <= i < 32:
        raise ValueError(i)
    if i < 24:
        return FAMILIES[i % 4]
    return "auto" if i < 28 else "wine"


def active(i):
    order = Random(f"axes/{i % 12}").sample(range(4), 4)
    return order[:2] if i < 12 else order[2:]


def synthetic(i, split):
    rng = Random(f"lens/{i}/{split}")
    a, b = active(i)
    slopes = Random(f"slopes/{i}").sample([2, -3, 1, 4], 4)

    def response(x):
        u, v = x[a], x[b]
        effect = (
            10 * (u - 1.5) * (v - 1.5),
            3 * abs(u - v),
            5 * abs(u - 1.5),
            10 * u / v,
        )[i % 4]
        return (
            10
            + sum(s * t for s, t in zip(x, slopes, strict=True))
            + effect
            + rng.gauss(0, 0.05)
        )

    if split == 1:
        grid = product((1.0, 1.5, 2.0), repeat=4)
    else:
        grid = (
            tuple(rng.uniform(1, 2) for _ in COLS)
            for _ in range(180 if split == 0 else 240)
        )
    return tuple((*x, response(x)) for x in grid)


@cache
def parts(i):
    k = domain(i)
    if i < 24:
        return tuple(synthetic(i, t) for t in range(3))
    raw = (ROOT / f"lens_{k}.txt").read_bytes()
    if sha256(raw).hexdigest() != HASH[k]:
        raise ValueError("data changed")
    records = [tuple(map(float, r.split())) for r in raw.splitlines()]
    keys = sorted({r[:4] for r in records})
    Random("lens/" + k).shuffle(keys)
    n = round(len(keys) / 5)
    hold = set(keys[:n])
    dev = set(keys[n + i % 4 :: 4])
    chunks = ([], [], [])
    for r in records:
        chunks[2 if r[:4] in hold else int(r[:4] in dev)].append(r)
    return tuple(tuple(c) for c in chunks)


@cache
def rows(i, split):
    train = parts(i)[0]
    if i < 24:
        return tuple(r[:4] for r in parts(i)[split])
    order = Random(f"lens-field/{i}").sample(range(4), 4)
    lo = list(map(min, zip(*train)))
    hi = list(map(max, zip(*train)))
    return tuple(
        tuple(1 + (r[j] - lo[j]) / (hi[j] - lo[j]) for j in order)
        for r in parts(i)[split]
    )


@cache
def errors(i, expr, hold=False):
    j = 2 if hold else 1
    train = rows(i, 0)
    x = train + rows(i, j)
    y = [r[-1] for r in parts(i)[0] + parts(i)[j]]
    try:
        col = [feature(expr, r) for r in x]
    except IndexError as exc:
        raise ValueError("unknown column") from exc
    return tuple(residual(y, [[1.0] * len(x), *zip(*x), col], len(train))[len(train) :])


@cache
def loss(i, expr, hold=False):
    return rmse(errors(i, expr, hold))


def score(i, expr, hold=False):
    return round(100 * loss(i, expr, hold) / loss(i, "0", hold), 6)


def run():
    return [
        dict(
            i=i,
            domain=domain(i),
            sizes=list(map(len, parts(i))),
            groups=[len({r[:4] for r in p}) for p in parts(i)],
            base=loss(i, "0"),
        )
        for i in range(32)
    ]


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
