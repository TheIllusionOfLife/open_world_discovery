"""Finite learners. Context is the high bit, local measurements have it off."""

from typing import NamedTuple
from itertools import combinations
from functools import cache
from random import Random
from statistics import mean
import json

FAMILIES = ("pair", "vote")


class Device(NamedTuple):
    old: tuple
    new: tuple
    local: tuple
    past: tuple
    test: tuple


@cache
def rules(f):
    n = 2 if f == "pair" else 3

    def label(x, bits):
        c = sum(x >> b & 1 for b in bits)
        return c % 2 if n == 2 else int(c >= 2)

    return tuple(
        tuple(label(x, bits) ^ flip for x in range(32))
        for bits in combinations(range(5), n)
        for flip in (0, 1)
    )


def device(f, i, split="access"):
    rng = Random(f"{split}/{f}/{i}")
    old = rng.choice([t for t in rules(f) if t[:16] != t[16:]])
    new = tuple(y ^ int(x & 3 == 3) for x, y in enumerate(old))
    local = (0, 15, *rng.sample(range(1, 15), 6))
    opp = tuple(rng.sample(range(16, 32), 14))
    return Device(old, new, local, opp[:6], opp[6:])


def fit(lib, target, ids):
    losses = [sum(t[x] != target[x] for x in ids) for t in lib]
    v = min(losses)
    return [t for t, e in zip(lib, losses) if e == v]


def accuracy(pop, target, ids):
    def hit(x):
        v = sum(1 if t[x] == target[x] else -1 for t in pop)
        return 0.5 if v == 0 else int(v > 0)

    return mean(hit(x) for x in ids)


def evaluate(f, d, y):
    lib = rules(f)
    msg = fit(lib, d.old, d.past)[0]
    checks = d.local[:2]
    fallback = fit(lib, y, checks)
    keep = all(msg[x] == y[x] for x in checks)

    def acc(p):
        return accuracy(p, y, d.test)

    return dict(
        peer=acc([msg] if keep else fallback),
        local=acc(fit(lib, y, d.local)),
        open=acc(fit(lib, y, d.past + checks)),
        short=acc(fallback),
        keep=keep,
    )


def report(rows):
    return {k: round(100 * mean(r[k] for r in rows), 4) for k in rows[0]}


def run():
    return {
        f: [
            report([evaluate(f, d, d[j]) for d in (device(f, i) for i in range(256))])
            for j in (0, 1)
        ]
        for f in FAMILIES
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
