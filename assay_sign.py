"""Decompose choosing a channel and choosing how to read it."""

from random import Random
import json
from assay_elimination import A, load, reward, scores, average


def plans(tip, rng):
    solo = sum([rng.sample(A, 4) for _ in range(3)], [])
    return solo, [tip if i % 4 < 2 else a for i, a in enumerate(solo)]


def fit(rows, g, acts, signed=True):
    n = [2] * 4
    wins = [1] * 4
    for x, a in zip(rows, acts, strict=True):
        n[a] += 1
        wins[a] += reward(x, g, a)
    options = [(a, i) for a in A for i in range(1 + signed)]
    return max(
        options, key=lambda p: (n[p[0]] - wins[p[0]] if p[1] else wins[p[0]]) / n[p[0]]
    )


def accuracy(test, pair):
    a, inv = pair
    return 1 - test[a] if inv else test[a]


def fold(name, g, source, own):
    expected = scores(source[0] + source[1], [j for j in A if j != g])
    tip = max(A, key=expected.__getitem__)
    test = scores(own[3], [g])
    rng = Random(f"sign/{name}/{g}")
    rows = []
    for i in range(0, 120, 12):
        train = own[2][i : i + 12]
        fixed = (tip, sum(reward(x, g, tip) for x in train) < 6)
        for _ in range(32):
            solo, guided = plans(tip, rng)
            pair = fit(train, g, guided)
            rows.append(
                dict(
                    signed=accuracy(test, pair),
                    unsigned=accuracy(test, fit(train, g, guided, False)),
                    solo=accuracy(test, fit(train, g, solo)),
                    copy=test[tip],
                    calibrated=accuracy(test, fixed),
                    inverted=pair[1],
                    changed=pair[0] != tip,
                )
            )
    return average(rows)


def summarize(data, fn):
    names = sorted(data)
    sites = {
        s: [fn(s, g, data[names[(i + 1) % len(names)]], data[s]) for g in A]
        for i, s in enumerate(names)
    }
    goals = [average([v[g] for v in sites.values()]) for g in A]
    return average(goals), goals, sites


def run():
    m, goals, sites = summarize(load(), fold)
    wins = sum(s[3]["signed"] > s[3]["unsigned"] for s in sites.values())
    ok = (
        m["signed"] >= 0.01 + max(m[k] for k in ("unsigned", "solo", "copy"))
        and m["signed"] > m["calibrated"]
        and wins >= 9
    )
    return dict(
        outcome="positive" if ok else "negative",
        mean=m,
        wins=wins,
        goals=goals,
        sites=sites,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
