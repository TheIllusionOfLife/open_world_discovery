import json
from collections import Counter
from itertools import product, combinations
from operator import itemgetter
from frontier_repair import library, GRID, INIT, BUNDLES, signature


def counts(pool, targets, indices):
    key = itemgetter(*indices)
    c = Counter(map(key, pool))
    return len(c), sum(c[key(t)] == 1 for t in targets)


def run():
    pool = set(library().values())
    targets = {
        signature(f"{n}*{a}+{m}*{b}")
        for n, m, a, b in product(
            range(1, 6),
            range(1, 6),
            ("x*x", "x*y", "y*y", "min(x,y)", "max(x,y)"),
            "xy",
        )
    }
    if not targets <= pool:
        raise ValueError("missing target")

    def evaluate(points):
        return counts(pool, targets, [GRID.index(p) for p in INIT + points])

    out = dict(spread=evaluate(BUNDLES[2]))
    for k in range(3):
        rows = {
            p: evaluate(p) for p in combinations([x for x in GRID if x not in INIT], k)
        }
        out[str(k)] = dict(
            total=len(rows),
            full=sum(v[0] == len(pool) for v in rows.values()),
            targets=sum(v[1] == len(targets) for v in rows.values()),
            best_target=max(v[1] for v in rows.values()),
            best_full=max(rows.values()),
            example=max(rows, key=rows.get),
        )
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
