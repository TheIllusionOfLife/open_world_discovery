import json
from itertools import combinations
from statistics import median_low
from functools import cache
from lever_space import TABLES, EDGE as EDGE, VOTE as VOTE, means

RULES = {
    f"E{mask}{sign}": "".join(str(((i & mask).bit_count() % 2) ^ b) for i in range(8))
    for mask in [3, 5, 6]
    for b, sign in enumerate("+-")
}
RULES.update({f"Q{x}": "".join(VOTE[i ^ x] for i in range(8)) for x in range(8)})


def matches(pop, t, ids):
    return [p for p in pop if all(p[i] == t[i] for i in ids)]


def consensus(pop):
    return "".join(str(int(row.count("1") > len(row) / 2)) for row in zip(*pop))


@cache
def sample(t, n=3):
    counts = {
        ids: len(matches(RULES.values(), t, ids)) for ids in combinations(range(8), n)
    }
    m = median_low(counts.values())
    return next(k for k, v in counts.items() if v == m)


def score(t, ids):
    pop = matches(RULES.values(), t, ids)
    pred = consensus(pop)
    return dict(
        unique=len(pop) == 1,
        left=len(pop),
        unrestricted=len(matches(TABLES, t, ids)),
        unseen=sum(t[j] != pred[j] for j in range(8) if j not in ids) / (8 - len(ids)),
    )


def run():
    return dict(
        metrics={
            n: means(
                [
                    score(t, ids)
                    for t in RULES.values()
                    for ids in combinations(range(8), n)
                ]
            )
            for n in range(1, 8)
        },
        selected={k: sample(t) for k, t in RULES.items()},
    )


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
