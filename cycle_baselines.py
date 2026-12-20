import json
from collections import Counter, defaultdict
from statistics import mean
from itertools import combinations
from frontier_laws import FAMILIES, lab


def hits(rows, i, j, k):
    bins = defaultdict(list)
    for r in rows:
        bins[r[i], r[j if r[i] == "0" else k]].append(r[3:])
    return sum(max(Counter(c).values()) for g in bins.values() for c in zip(*g))


def bounds(rows):
    size = len(rows) * (len(rows[0]) - 3)
    single = [hits(rows, i, i, i) for i in range(3)]
    pairs = {(i, j): hits(rows, i, j, j) for i, j in combinations(range(3), 2)}
    rank = {p: sum(single[i] for i in p) for p in pairs}
    top = mean(v for p, v in pairs.items() if rank[p] == max(rank.values()))
    policies = [
        hits(rows, i, j, k)
        for i in range(3)
        for j in range(3)
        for k in range(3)
        if i != j and i != k
    ]
    return dict(
        random=mean(pairs.values()) / size,
        top=top / size,
        fixed=max(pairs.values()) / size,
        adaptive=max(policies) / size,
    )


def summary(tasks):
    values = [bounds(r) for r in tasks]
    return {k: mean(v[k] for v in values) for k in values[0]} | dict(
        gap_hits=dict(
            sorted(
                Counter(
                    round(24 * (v["adaptive"] - v["fixed"])) for v in values
                ).items()
            )
        )
    )


def run():
    return {f: summary(lab(f, f"dev/{i}") for i in range(80)) for f in FAMILIES}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
