import json
from split_author import error, avg, DEV
from split_pair import read
from itertools import product
from math import comb


def family():
    return [
        "+".join(f"{w}*{c}" for w, c in zip(t, "DCST") if w)
        for t in product(range(3), repeat=4)
        if 1 in t
    ]


def probs(n, k):
    return [comb(n - i - 1, k - 1) / comb(n, k) for i in range(n)]


def evaluate(e, rs):
    z = [error(e, r) for r in rs]
    d = [r["before"] - v for r, v in zip(rs, z)]
    return [avg(z), avg(max(x, 0) for x in d), avg(max(-x, 0) for x in d)]


def run():
    src = read("author")
    arms = src["arms"] | dict(linear=family(), fixed=["D"])
    scores = {
        e: {k: evaluate(e, rs) for k, rs in src["records"].items()}
        for e in sorted(set(sum(arms.values(), [])))
    }
    out = {}
    for k in DEV:
        out[k] = {}
        for a, es in arms.items():
            order = sorted(
                es, key=lambda e: sum(scores[e][v][0] for v in DEV if v != k)
            )
            p = probs(len(es), min(6, len(es)))
            vals = [scores[e][k] for e in order]
            out[k][a] = dict(
                first=order[0],
                unselected=avg(t[0] for t in vals),
                selected=[
                    round(sum(x * y for x, y in zip(z, p)), 6) for z in zip(*vals)
                ],
            )
    return dict(
        metrics={
            a: list(map(avg, zip(*(out[k][a]["selected"] for k in DEV)))) for a in arms
        },
        folds=out,
        scores=scores,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
