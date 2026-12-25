"""Choose which training outcomes to reveal before independent deployment."""

from collections import defaultdict
import json
from random import Random
from statistics import mean
from assay_advice import partition
from assay_goals import COLORS, INDEX, fit, matrix, gains, summarize
from assay_migration import TARGETS, foreign, panels


def votes(ref, rows, t):
    pred = fit(ref, TARGETS)
    return [tuple(pred(t, a, r) for a in INDEX) for r in rows]


def queries(v, expert, order):
    def opposition(i):
        return sum(x != v[i][expert] for x in v[i])

    def split(i):
        n = sum(v[i])
        return min(n, 4 - n)

    return dict(
        targeted=sorted(order, key=opposition, reverse=True)[:8],
        split=sorted(order, key=split, reverse=True)[:8],
        uniform=order[:8],
    )


def update(observed, ids, expert):
    correct = [sum(observed[i][a] for i in ids) for a in INDEX]
    pick = max(INDEX, key=correct.__getitem__)
    return pick if (correct[pick] - correct[expert]) * 8 >= len(ids) else expert


def study(color):
    ref, _, train, _ = partition(color)
    _, outcomes, held = panels(color)
    m = matrix(held)
    expert = foreign(color)
    predictions = [votes(ref, train, t) for t in INDEX]
    batches = []
    rates = defaultdict(list)
    for b in range(12):
        scores = defaultdict(list)
        start = 32 * b
        for t, a in enumerate(expert):
            v = predictions[t][start : start + 32]
            truth = [r[t] for r in outcomes[start : start + 32]]
            scores["copy"].append(m[t][a])
            scores["full"].append(m[t][update(truth, range(32), a)])
            for rep in range(32):
                order = Random(f"ask/{color}/{b}/{t}/{rep}").sample(range(32), 32)
                requested = queries(v, a, order)
                rates["same_targeted_split"].append(
                    set(requested["targeted"]) == set(requested["split"])
                )
                for name, ids in requested.items():
                    j = update(truth, ids, a)
                    scores[name].append(m[t][j])
                    rates[name + "_changed"].append(j != a)
                    rates[name + "_damage"].append(m[t][j] < m[t][a])
                    rates[name + "_unanimous"].append(
                        mean(len(set(v[i])) == 1 for i in ids)
                    )
        batches.append(dict(scores={k: mean(vals) for k, vals in scores.items()}))
    pairs = {}
    for k in ("split", "uniform", "copy"):
        ds = [x["scores"]["targeted"] - x["scores"][k] for x in batches]
        pairs[k] = [min(ds), max(ds)]
    return summarize(batches) | dict(
        rates={k: mean(v) for k, v in rates.items()}, paired_range=pairs
    )


def run():
    results = {c: study(c) for c in COLORS}
    d = gains(results, "targeted")
    ok = (
        min(d["split"], d["uniform"]) >= 0.005
        and d["copy"] > 0
        and all(
            r["accuracy"]["targeted"] >= r["accuracy"]["uniform"]
            for r in results.values()
        )
    )
    return dict(
        outcome="positive" if ok else "negative",
        gains=d,
        missing_by_reason=dict(invalid_assay=0, unavailable_labels=0),
        types=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
