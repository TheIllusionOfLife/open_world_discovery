import json
from itertools import combinations
from random import Random
from statistics import mean
from transfer_access import fit, accuracy, report, rules, FAMILIES

CHECKS = (0, 15)


def choose(lib, panel, y):
    remaining = set(panel)
    chosen = []
    for _ in range(6):

        def loss(i):
            n = sum(t[i] for t in lib)
            return (max(n, len(lib) - n), i)

        x = min(remaining, key=loss)
        remaining.remove(x)
        chosen.append(x)
        lib = [t for t in lib if t[x] == y[x]]
    return tuple(chosen)


def panel(f, i):
    lib = rules(f)
    ids = tuple(sorted(Random(f"acquire/{f}/{i}").sample(range(16, 32), 8)))
    test = sorted(set(range(16, 32)) - set(ids))
    options = list(combinations(ids, 6))

    def distinct(s):
        return len({tuple(t[x] for x in s + CHECKS) for t in lib})

    best = max(options, key=distinct)
    out = []
    for y in lib:
        if y[:16] == y[16:]:
            continue
        row = {}
        for key, sets in dict(
            random=options, fixed=[best], adaptive=[choose(lib, ids, y)], full=[ids]
        ).items():
            pops = [fit(lib, y, s + CHECKS) for s in sets]
            row[key + "_id"] = mean(len(p) == 1 for p in pops)
            row[key + "_acc"] = mean(accuracy(p, y, test) for p in pops)
        out.append(row)
    return {k: mean(r[k] for r in out) for k in out[0]}


if __name__ == "__main__":
    print(
        json.dumps(
            {f: report([panel(f, i) for i in range(128)]) for f in FAMILIES}, indent=2
        )
    )
