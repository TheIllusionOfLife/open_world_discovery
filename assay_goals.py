"""Practice routing a single real assay for different prediction targets."""

from collections import Counter
from functools import cache
import json
from random import Random
from statistics import mean, median
from assay_advice import COLORS, learn, partition

GOALS = (8, 7, 5, 4)
TESTS = (0, 3, 6, 10)
INDEX = range(4)


def cutoffs(ref, goals=GOALS):
    return {j: median(r[j] for r in ref) for j in goals + TESTS}


def fit(ref, goals=GOALS):
    cuts = cutoffs(ref, goals)
    lookup = {}
    for a, j in enumerate(TESTS):
        for bit in (False, True):
            subset = [r for r in ref if (r[j] >= cuts[j]) == bit]
            for t, k in enumerate(goals):
                lookup[t, a, bit] = mean(r[k] >= cuts[k] for r in subset) >= 0.5
    return lambda t, a, r: lookup[t, a, r[TESTS[a]] >= cuts[TESTS[a]]]


@cache
def tables(color, goals=GOALS):
    ref, *parts = partition(color)
    cuts = cutoffs(ref, goals)
    pred = fit(ref, goals)

    def row(r):
        return tuple(
            tuple(pred(t, a, r) == (r[k] >= cuts[k]) for a in INDEX)
            for t, k in enumerate(goals)
        )

    return tuple(tuple(map(row, p)) for p in parts)


def matrix(rows):
    return tuple(tuple(mean(r[t][a] for r in rows) for a in INDEX) for t in INDEX)


def best(m):
    return tuple(max(INDEX, key=row.__getitem__) for row in m)


def score(m, p):
    return mean(m[t][p[t]] for t in INDEX)


def modal(p):
    counts = Counter(p)
    return (max(INDEX, key=lambda j: counts[j]),) * 4


def schedule(teacher, seed):
    rng = Random(seed)
    goals = [j for _ in range(8) for j in rng.sample(list(INDEX), 4)]
    solo = [rng.randrange(4) for _ in goals]
    slots = [i for i in range(len(goals)) if i // 4 % 2 == 0]
    guided = solo.copy()
    for i in slots:
        guided[i] = teacher[goals[i]]
    replay = guided.copy()
    for i, j in zip(slots, rng.sample(slots, len(slots)), strict=True):
        replay[i] = guided[j]
    return goals, dict(solo=solo, guided=guided, replay=replay)


def student(rows, goals, actions):
    return learn(
        [(t, a, r[t][a]) for r, t, a in zip(rows, goals, actions, strict=True)]
    )


def context(color):
    peer, train, test = tables(color)
    return best(matrix(peer)), train, matrix(test)


def summarize(records):
    keys = records[0]["scores"]
    return dict(
        accuracy={k: mean(r["scores"][k] for r in records) for k in keys},
        records=records,
    )


def study(color):
    teacher, train, m = context(color)
    records = []
    for i in range(12):
        goals, actions = schedule(teacher, f"goals/{color}/{i}")
        policies = {
            k: student(train[i * 32 : i * 32 + 32], goals, v)
            for k, v in actions.items()
        }
        policies["constant"] = modal(policies["guided"])
        records.append(
            dict(
                policies=policies,
                distinct=len(set(policies["guided"])),
                scores={k: score(m, p) for k, p in policies.items()},
            )
        )
    fixed = [score(m, (a,) * 4) for a in INDEX]
    result = summarize(records)
    for k in ("solo", "replay", "constant"):
        d = [r["scores"]["guided"] - r["scores"][k] for r in records]
        result.setdefault("paired_ranges", {})[k] = [min(d), max(d)]
    return result | dict(
        teacher=teacher,
        teacher_score=score(m, teacher),
        held=m,
        uniform=mean(fixed),
        fixed=fixed,
        ceiling=score(m, best(m)),
        headroom=score(m, best(m)) - max(fixed),
    )


def gains(results, arm):
    names = next(iter(results.values()))["accuracy"]
    return {
        k: mean(d["accuracy"][arm] - d["accuracy"][k] for d in results.values())
        for k in names
        if k != arm
    }


def run():
    results = {c: study(c) for c in COLORS}
    delta = gains(results, "guided")
    main = min(delta["solo"], delta["replay"])
    ok = (
        main >= 0.01
        and delta["constant"] >= 0.03
        and all(
            r["headroom"] >= 0.05
            and r["accuracy"]["guided"]
            > max(r["accuracy"][k] for k in ("solo", "replay"))
            for r in results.values()
        )
    )
    return dict(
        outcome="positive" if ok else "negative",
        gains=delta,
        three_points=main >= 0.03,
        missing_by_reason=dict(unavailable=0, missing_action=0),
        types=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
