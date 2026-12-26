"""Does negative advice from a different customer segment transfer?"""

import json
from collections import Counter
from datetime import timedelta
from random import Random
from statistics import mean
from assay_commute import HOURS, days, split, pairs
from assay_advice import learn
from assay_goals import gains

SEGMENTS = ("registered", "casual")
A = range(4)


def data(segment):
    calendar = days()

    def project(rows, targets):
        return [
            {
                j: int(calendar[r.day][j][segment])
                >= int(calendar[r.day - timedelta(days=7)][j][segment])
                for j in HOURS + targets
            }
            for r in rows
        ]

    peer, train, held = split()
    return project(peer, (18, 19)), project(train, (18, 19)), project(held, (17,))


def actions(top, bottom, seed):
    rng = Random(seed)
    bans = {"veto": bottom} | {f"other{i}": (bottom + i) % 4 for i in (1, 2, 3)}
    out = {k: [] for k in ("solo", "favorite", *bans)}
    for i in range(24):
        order = rng.sample(list(A), 4)
        guided = i % 2 == i // 2 % 2
        out["solo"].append(order[0])
        out["favorite"].append(top if guided else order[0])
        for name, ban in bans.items():
            out[name].append(next(j for j in order if not guided or j != ban))
    return out


def fit(rows, plan):
    return learn(
        [
            (0, a, rows[i // 2][HOURS[a]] == rows[i // 2][18 + i % 2])
            for i, a in enumerate(plan)
        ]
    )[0]


def rates(rows, targets):
    return [mean(r[h] == r[t] for r in rows for t in targets) for h in HOURS]


def study(color):
    peer = data(SEGMENTS[1 - SEGMENTS.index(color)])[0]
    _, train, held = data(color)
    teacher = rates(peer, (18, 19))
    top = max(A, key=teacher.__getitem__)
    bottom = min(A, key=teacher.__getitem__)
    score = rates(held, (17,))
    counts = Counter()
    batches = []
    for b in range(10):
        schedules = [actions(top, bottom, f"veto/{color}/{b}/{i}") for i in range(128)]
        picks = [
            {k: fit(train[12 * b : 12 * b + 12], v) for k, v in s.items()}
            for s in schedules
        ]
        counts.update(p["veto"] for p in picks)
        vals = {k: mean(score[p[k]] for p in picks) for k in picks[0]}
        vals.update(copy=score[top], placebo=mean(vals[f"other{i}"] for i in (1, 2, 3)))
        batches.append(vals)
    ranges = {}
    for k in ("solo", "favorite", "placebo", "copy"):
        diffs = [x["veto"] - x[k] for x in batches]
        ranges[k] = [min(diffs), max(diffs)]
    return dict(
        accuracy={k: mean(b[k] for b in batches) for k in batches[0]},
        teacher=teacher,
        favorite=HOURS[top],
        ban=HOURS[bottom],
        test=score,
        best=max(score),
        veto_choices=[counts[a] for a in A],
        return_to_ban=counts[bottom] / 1280,
        paired_ranges=ranges,
        batches=batches,
    )


def run():
    results = {k: study(k) for k in SEGMENTS}
    g = gains(results, "veto")
    ok = (
        min(g[k] for k in ("favorite", "solo", "placebo")) >= 0.005
        and g["copy"] > 0
        and all(
            x["accuracy"]["veto"] > x["accuracy"]["favorite"] for x in results.values()
        )
    )
    return dict(
        outcome="positive" if ok else "negative",
        gains=g,
        missing_by_reason=dict(
            incomplete_pairs=sum(pairs(y)[1] for y in [2011, 2012]), invalid=0
        ),
        segments=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
