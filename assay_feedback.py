"""Separate reward alignment from the action distribution supplied by a teacher."""

from collections import Counter
from itertools import combinations
import json
from random import Random
from statistics import mean
from assay_goals import INDEX, COLORS, schedule, context, student, score
from assay_advice import learn


def shuffled(actions, rewards, scores):
    slots = range(len(actions))
    values = []
    for good in combinations(slots, sum(rewards)):
        chosen = learn([(0, a, i in good) for i, a in enumerate(actions)])[0]
        values.append(scores[chosen])
    return mean(values)


def copy_choice(actions):
    counts = Counter(actions)
    winners = [a for a in INDEX if counts[a] == max(counts.values())]
    return winners[0], len(winners) > 1


def contrast(scores):
    g, r = scores["guided"], scores["replay"]
    advantage = g["true"] - r["true"]
    return dict(
        advantage=advantage,
        alignment=advantage - (g["shuffle"] - r["shuffle"]),
        over_copy=g["true"] - g["copy"],
    )


def trial(rows, goals, actions, m, teacher):
    policy = student(rows, goals, actions)
    copies = []
    random_scores = []
    ties = 0
    for t in INDEX:
        obs = [
            (a, row[t][a])
            for row, j, a in zip(rows, goals, actions, strict=True)
            if j == t
        ]
        acts, rewards = zip(*obs, strict=True)
        pick, tie = copy_choice(acts)
        copies.append(pick)
        ties += tie
        random_scores.append(shuffled(acts, rewards, m[t]))
    return dict(
        true=score(m, policy),
        shuffle=mean(random_scores),
        copy=score(m, copies),
        ties=ties,
        agreement=mean(x == y for x, y in zip(copies, teacher, strict=True)),
    )


def study(color):
    teacher, train, m = context(color)
    rows = list(train)
    Random("feedback/" + color).shuffle(rows)
    histories = []
    for i in range(12):
        goals, plans = schedule(teacher, f"feedback/{color}/{i}")
        histories.append(
            {
                arm: trial(rows[32 * i : 32 * (i + 1)], goals, a, m, teacher)
                for arm, a in plans.items()
            }
        )
    scores = {
        arm: {k: mean(h[arm][k] for h in histories) for k in histories[0][arm]}
        for arm in histories[0]
    }
    return dict(
        contrasts=contrast(scores),
        scores=scores,
        peer=score(m, teacher),
        paired=[contrast(h) for h in histories],
        histories=histories,
    )


def run():
    results = {c: study(c) for c in COLORS}
    d = [r["contrasts"] for r in results.values()]
    copy = mean(x["over_copy"] for x in d)
    ok = copy >= 0.01 and all(x["advantage"] > 0 and x["alignment"] >= 0.01 for x in d)
    return dict(
        outcome="positive" if ok else "negative",
        over_copy=copy,
        missing_by_reason=dict(invalid_assay=0, missing_action=0),
        types=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
