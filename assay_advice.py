"""Learn follow-up assay policies from practice, then disconnect the peer."""

from bisect import bisect_right
from collections import Counter
import csv
from functools import cache
from hashlib import sha256
from heapq import nsmallest
import json
from pathlib import Path
from random import Random
from statistics import mean, pstdev

COLORS = ("red", "white")
ACTIONS = (0, 3, 1, 9)
DIGESTS = (
    "4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e",
    "76c3f809815c17c07212622f776311faeb31e87610d52c26d87d6e361b169836",
)


@cache
def partition(color):
    path = Path(__file__).parent / f"evidence/wine_{color}.csv"
    if sha256(path.read_bytes()).hexdigest() != DIGESTS[COLORS.index(color)]:
        raise ValueError("data mismatch")
    recipes = {}
    with path.open() as f:
        for row in list(csv.reader(f, delimiter=";"))[1:]:
            r = tuple(map(float, row))
            recipes.setdefault(r[:10], r)
    rows = sorted(
        recipes.values(),
        key=lambda r: sha256(f"assay-v1/{color}/{r[:10]}".encode()).digest(),
    )
    a, b = 3 * len(rows) // 10, len(rows) // 2
    return rows[:a], rows[a:b], rows[b : b + 384], rows[b + 384 :]


def label(row):
    return int(row[10] >= 10.5)


def classifier(ref, j):
    sx = pstdev(r[7] for r in ref)
    sy = pstdev(r[j] for r in ref) if j is not None else 1

    def encode(r):
        return r[7] / sx, r[j] / sy if j is not None else 0

    known = [(*encode(r), i, label(r)) for i, r in enumerate(ref)]

    def predict(row):
        x, y = encode(row)
        near = nsmallest(
            11, (((x - u) ** 2 + (y - v) ** 2, i, z) for u, v, i, z in known)
        )
        return int(sum(t[2] for t in near) >= 6)

    return predict


def learn(log):
    n = Counter((s, a) for s, a, _ in log)
    k = Counter((s, a) for s, a, y in log if y)
    return tuple(
        max(range(4), key=lambda a: (1 + k[s, a]) / (2 + n[s, a])) for s in range(4)
    )


def assign(states, teacher, seed):
    rng = Random(seed)
    solo = [rng.randrange(4) for _ in states]
    guided = solo.copy()
    guided[::2] = [teacher[s] for s in states[::2]]
    replay = guided.copy()
    replay[::2] = rng.sample(guided[::2], len(guided[::2]))
    return dict(solo=solo, guided=guided, replay=replay)


def exam(policy, test, seed):
    actions = [policy[s] for s, _ in test]
    return actions, Random(seed).sample(actions, len(actions))


def success(actions, test):
    return sum(y[a] for a, (_, y) in zip(actions, test, strict=True))


def full(rows):
    return learn([(s, a, v) for s, y in rows for a, v in enumerate(y)])


@cache
def panels(color):
    ref, peer, practice, test = partition(color)
    sorted_d = sorted(r[7] for r in ref)
    bounds = [sorted_d[len(ref) * i // 4] for i in range(1, 4)]
    models = [classifier(ref, j) for j in ACTIONS]

    def outcomes(rows):
        return [
            (bisect_right(bounds, r[7]), tuple(m(r) == label(r) for m in models))
            for r in rows
        ]

    return outcomes(peer), outcomes(practice), outcomes(test)


def history(rows, teacher, seed):
    schedules = assign([s for s, _ in rows], teacher, seed)
    return {
        arm: learn([(s, a, y[a]) for a, (s, y) in zip(actions, rows, strict=True)])
        for arm, actions in schedules.items()
    }


def study(color):
    ref, peer, practice, held = partition(color)
    advice, train, test = panels(color)
    teacher = full(advice)
    policies = [
        history(train[i : i + 32], teacher, f"{color}/{i}") for i in range(0, 384, 32)
    ]
    stats = []
    for i, group in enumerate(policies):
        hits = {}
        for arm, p in group.items():
            actions, permuted = exam(p, test, f"swap/{color}/{i}")
            hits[arm] = success(actions, test)
            if arm == "guided":
                hits["swapped"] = success(permuted, test)
        stats.append(dict(policy=group, hits=hits))
    n = len(test)
    accuracy = {
        key: mean(row["hits"][key] for row in stats) / n for key in stats[0]["hits"]
    }
    density = classifier(ref, None)
    fixed = [success([a] * n, test) / n for a in range(4)]
    diagnostics = dict(
        density=mean(density(r) == label(r) for r in held),
        fixed=fixed,
        best_fixed=max(fixed),
        teacher=success(exam(teacher, test, "t")[0], test) / n,
        quartile_ceiling=success(exam(full(test), test, "q")[0], test) / n,
    )
    paired = {}
    for arm in ("solo", "replay", "swapped"):
        v = [(r["hits"]["guided"] - r["hits"][arm]) / n for r in stats]
        paired[arm] = [min(v), max(v)]
    return dict(
        accuracy=accuracy,
        paired_range=paired,
        diagnostics=diagnostics,
        teacher=teacher,
        sizes=list(map(len, [ref, peer, practice, held])),
        records=stats,
    )


def run():
    result = {c: study(c) for c in COLORS}
    acc = [v["accuracy"] for v in result.values()]
    gains = {
        key: mean(a["guided"] - a[key] for a in acc)
        for key in ("solo", "replay", "swapped")
    }
    ok = (
        all(
            gains[k] >= 0.01 and all(a["guided"] > a[k] for a in acc)
            for k in ("solo", "replay")
        )
        and gains["swapped"] >= 0.005
    )
    return dict(
        outcome="positive" if ok else "negative",
        gains=gains,
        three_points=min(gains["solo"], gains["replay"]) >= 0.03,
        missing_by_reason=dict(invalid_assay=0, missing_decision=0),
        types=result,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
