import json
from random import Random
from math import log2
from statistics import mean
from transfer_tag import quality, result
from transfer_selection import interval

worlds = [(o, a, b) for o in range(2) for a in (0, 0.2) for b in (0, 0.2)]
rates = [
    [
        (0.75 if j % 2 else quality(0.85 if j // 2 == o else 0.15)) - (a, b)[j // 2]
        for o, a, b in worlds
    ]
    for j in range(4)
]


def update(w, j, y):
    v = [x * (p if y else 1 - p) for x, p in zip(w, rates[j])]
    s = sum(v)
    return [x / s for x in v]


def entropy(p):
    return -sum(x * log2(x) for x in (p, 1 - p) if x > 0)


def info(w, j):
    u = sum(x * p for x, p in zip(w, rates[j]))
    return entropy(sum(w[:4])) - sum(
        m * entropy(sum(update(w, j, y)[:4])) for y, m in enumerate((1 - u, u))
    )


def trial(i):
    r = Random(f"requests/{i}")
    z = r.randrange(8)
    stream = [r.random() for _ in range(96)]

    def fit(kind):
        w = [1 / 8] * 8
        for k, u in enumerate(stream):
            j = k % 4 if kind == 0 else max(range(4), key=lambda j: info(w, j))
            w = update(w, j, u < rates[j][z if kind != 2 else r.randrange(8)])
        return int((sum(w[:4]) > 0.5) == (z < 4))

    return [fit(k) for k in range(3)]


def run():
    v = [trial(i) for i in range(4096)]
    gap = result(0.85)["mix"] - result(0.15)["mix"]
    return dict(
        arms=[
            (
                mean(x),
                result(0.15 + 0.7 * mean(x))["mix"],
                result(0.15 + 0.7 * mean(x))["shift"],
            )
            for x in zip(*v)
        ],
        ci=interval([gap * (a - b) for b, a, _ in v]),
        solo=result(0.5)["solo"],
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
