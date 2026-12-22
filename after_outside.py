import json
from after_active import batches, pick, decide, flip, score, summarize

MODES = ("same", "left", "right", "swap")


def alter(data, a, mode):
    b, c = [k for k in range(3) if k != a]

    def transform(x):
        if mode == "swap":
            u = list(x)
            u[b], u[c] = u[c], u[b]
            return tuple(u)
        if mode == "same":
            return x
        return flip(x, b if mode == "left" else c)

    return [(transform(x), y, w) for x, y, w in data]


def active(old, pool, a, m):
    ids = pick(old, a, [x for x, y, w in pool], 2)
    return decide(old, a, m, [pool[i] for i in ids])


def run(mode):
    d = {"active": [], "random": []}
    for rows, r, data, pool in batches(0, 768):
        a, m = r["first"], r["moves"][1:]
        old = alter(data, a, mode)
        for k, v in dict(
            active=active(old, pool, a, m), random=decide(old, a, m, pool[:2])
        ).items():
            d[k].append(score(rows, (a, *v)) - r["true"])
    return {k: summarize(v) for k, v in d.items()}


if __name__ == "__main__":
    print(json.dumps({m: run(m) for m in MODES}, indent=2))
