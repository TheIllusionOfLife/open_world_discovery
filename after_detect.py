import json
from collections import Counter
from statistics import mean
from after_outside import alter, active, MODES
from after_active import batches, flip, score
from after_samples import inputs, case, SPLIT


def distance(p, q):
    def dist(rows):
        v = Counter()
        for x, _, w in rows:
            v[x] += w
        return {k: c / v.total() for k, c in v.items()}

    u, v = dist(p), dist(q)
    return sum(abs(u.get(k, 0) - v.get(k, 0)) for k in u.keys() | v.keys()) / 2


def gap(old, new, a):
    return min(
        distance(old, new), distance([(flip(x, a), y, w) for x, y, w in old], new)
    )


def run(mode):
    exact = []
    for r in inputs().values():
        rows = case(SPLIT, r["i"], r["j"])[0]
        a = r["first"]
        exact.append(gap(alter(rows, a, mode), rows, a))
    flags = []
    d = []
    for rows, r, data, pool in batches(0, 896):
        a, m = r["first"], r["moves"][1:]
        old = alter(data, a, mode)
        unit = [(x, y, 1) for x, y, w in old + pool]
        flags.append(gap(unit[:12], unit[12:], a) > 0.5)
        d.append(score(rows, (a, *active(old, pool, a, m))) - r["true"])
    return dict(
        indistinguishable=sum(x < 1e-12 for x in exact),
        flag=mean(flags),
        raw=mean(d),
        screened=mean(0 if f else v for v, f in zip(d, flags)),
    )


if __name__ == "__main__":
    print(json.dumps({m: run(m) for m in MODES}, indent=2))
