import json
from itertools import combinations
from statistics import mean
from random import Random
from functools import lru_cache
from transfer_access import fit, accuracy, rules, report, FAMILIES

PAIRS = list(combinations(range(16), 2))


def identified(groups, ids):
    return sum(sum(all(y[x] == p[0][x] for x in ids) for y in p) == 1 for p in groups)


@lru_cache(maxsize=2048)
def target(p):
    return max(
        PAIRS,
        key=lambda q: identified(
            [tuple([y] + [z for z in p if z != y]) for y in p if y[:16] != y[16:]], q
        ),
    )


def panel(f, i):
    lib = rules(f)
    ids = Random(f"target/{f}/{i}").sample(range(16, 32), 8)
    test = sorted(set(range(16, 32)) - set(ids))
    truth = [y for y in lib if y[:16] != y[16:]]
    pops = [fit(lib, y, ids[:6]) for y in truth]
    blind = max(
        PAIRS,
        key=lambda q: identified(
            [(y, *[z for z in p if z != y]) for y, p in zip(truth, pops)], q
        ),
    )
    out = []
    for j, (y, p) in enumerate(zip(truth, pops)):
        r = {}
        for k, q in dict(
            target=target(tuple(p)),
            blind=blind,
            wrong=target(tuple(pops[j - 1])),
            original=(0, 15),
        ).items():
            left = fit(p, y, q)
            r[k] = len(left) == 1
            r[k + "_acc"] = accuracy(left, y, test)
        out.append(r)
    return {k: mean(r[k] for r in out) for k in out[0]}


if __name__ == "__main__":
    print(
        json.dumps(
            {f: report([panel(f, i) for i in range(128)]) for f in FAMILIES}, indent=2
        )
    )
