"""Two-measurement lab with a response-dependent second instrument."""

import json
from itertools import product
from random import Random
from statistics import mean

KEYS = "ABC"
POLICIES = tuple(map("".join, product(KEYS, repeat=3)))
FAMILIES = ("copy", "parity", "gate", "switch")


def world(family, seed, rule):
    if family not in FAMILIES or rule not in POLICIES:
        raise ValueError("unknown law")
    rng = Random(f"lab/{family}/{seed}")
    first, low, high = ("".join(rng.sample(KEYS, 3)) for _ in range(3))
    while high.index(rule[2]) == low.index(rule[1]):
        high = "".join(rng.sample(KEYS, 3))
    rows = list(product(range(2), repeat=4))
    rng.shuffle(rows)
    flip = rng.randrange(2)
    signs = rng.choices((0, 1), k=4)
    order = rng.sample(range(4), 4)
    targets = []
    for x, y, _, _ in rows:
        a, b = x ^ flip, y
        bits = {
            "copy": [a, b, b, b],
            "parity": [a, b, a ^ b, a ^ b],
            "gate": [a, b, a & b, a | b],
            "switch": [a, b, b if a else 1 - b, b if a else 0],
        }[family]
        targets.append([bits[i] ^ signs[i] for i in order])
    return dict(first=first, ports=[low, high], rows=rows, targets=targets, rule=rule)


def predict(targets, alive):
    return [
        int(2 * sum(targets[i][j] for i in alive) > len(alive))
        for j in range(len(targets[0]))
    ]


def trace(w, policy, fixed_port=None):
    rule = w["rule"]
    xcol = 0 if policy[0] == rule[0] else 2
    for bit in range(2):
        alive = [i for i, r in enumerate(w["rows"]) if r[xcol] == bit]
        port = (
            w["ports"][bit][fixed_port] if fixed_port is not None else policy[1 + bit]
        )
        ycol = (1 if port == rule[1 + bit] else 3) if xcol == 0 else 0
        forecast = predict(w["targets"], alive)
        for reading in range(2):
            ids = [i for i in alive if w["rows"][i][ycol] == reading]
            final = predict(w["targets"], ids)
            yield dict(
                bit=bit,
                port=port,
                reading=reading,
                ids=ids,
                before=forecast,
                after=final,
            )


def score(w, paths):
    return mean(
        int(x == y)
        for path in paths
        for i in path["ids"]
        for x, y in zip(w["targets"][i], path["after"], strict=True)
    )


def play(w, policy):
    return score(w, trace(w, policy))


def fixed(w):
    return max(score(w, trace(w, k + "AA", p)) for k in KEYS for p in range(3))


def summarize(family):
    labs = [world(family, i, p) for i, p in enumerate(POLICIES)]
    return dict(
        adaptive=mean(play(w, w["rule"]) for w in labs),
        fixed=mean(map(fixed, labs)),
        random=mean(play(w, p) for w in labs for p in POLICIES),
        pooled_initial=mean(
            play(w, next(c for c in KEYS if c != w["rule"][0]) + "AA") for w in labs
        ),
    )


if __name__ == "__main__":
    print(json.dumps({f: summarize(f) for f in FAMILIES}, indent=2))
