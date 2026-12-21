import json
from collections import defaultdict
from itertools import combinations
from lever_library import RULES, consensus, sample, matches, means

SETS = list(combinations(range(8), 3))


def log(k, ids):
    return " ".join(f"{i:03b}={RULES[k][i]}" for i in ids)


def twins(ids):
    groups = defaultdict(list)
    for k in RULES:
        groups[log(k, ids)].append(k)
    return [v for v in groups.values() if len(v) == 2]


def choose():
    ids = max(SETS, key=lambda a: len(twins(a)))
    return ids, twins(ids)


def audit(selector):
    def score(t):
        ids = selector(t)
        pop = matches(RULES.values(), t, ids)
        aware = [s for s in pop if selector(s) == ids]

        def err(v):
            p = consensus(v)
            return sum(a != b for a, b in zip(p, t)) / 5

        return dict(
            blind=err(pop),
            aware=err(aware),
            blind_unique=len(pop) == 1,
            aware_unique=len(aware) == 1,
        )

    return means([score(t) for t in RULES.values()])


def run():
    ids, pairs = choose()
    rows = [dict(ids=a, n=len(twins(a)), **audit(lambda t: a)) for a in SETS]
    return dict(
        metrics=dict(
            selected=audit(sample),
            fixed=audit(lambda t: SETS[0]),
            winner=audit(lambda t: ids),
        ),
        ids=ids,
        pairs=pairs,
        excluded=[k for k in RULES if k not in sum(pairs, [])],
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
