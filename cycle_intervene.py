import json
from itertools import product
from cycle_worlds import world, WORLDS
from cycle_baselines import hits


def value(rows, policy):
    if len(policy) != 2 or any(x not in "LR" for x in policy):
        raise ValueError(policy)
    return hits(rows, 0, *[1 + "LR".index(x) for x in policy]) / (
        len(rows) * (len(rows[0]) - 3)
    )


def oracle(rows):
    return max(map("".join, product("LR", repeat=2)), key=lambda p: value(rows, p))


def effects(rows, prior, policy):
    true = value(rows, policy)
    pre = value(rows, prior * 2)
    independent = sum(
        value(rows, policy[i] * 2) * sum(int(r[0]) == i for r in rows) for i in range(2)
    ) / len(rows)
    return dict(
        pre=pre,
        true=true,
        flip=value(rows, policy[::-1]),
        independent=independent,
        gain=true - pre,
        ceiling=value(rows, oracle(rows)),
    )


def run():
    out = {}
    for f in WORLDS:
        rows = world(f)
        prior = max("LR", key=lambda p: value(rows, p * 2))
        out[f] = {
            p: effects(rows, prior, p)
            for p in [oracle(rows), prior * 2, oracle(rows)[::-1]]
        }
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
