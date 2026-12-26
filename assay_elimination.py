"""Transfer negative measurement advice to a held pollutant and station."""

import csv
from hashlib import sha256
from pathlib import Path
from random import Random
import json
from statistics import mean

A = range(4)


def load():
    p = Path("evidence/beijing_pairs.csv")
    if (
        sha256(p.read_bytes()).hexdigest()
        != "8d011474d5c12475a491c08b1e877402150e2d9eca2751a032b1b4e42e811c06"
    ):
        raise ValueError("panel changed")
    data = {}
    with p.open() as f:
        for r in csv.DictReader(f):
            data.setdefault(r["station"], {}).setdefault(int(r["year"]), []).append(
                int(r["bits"])
            )
    if len(data) != 12 or any(len(s[2]) < 120 for s in data.values()):
        raise ValueError("missing practice")
    return data


def reward(x, g, a):
    return ((x >> g) ^ (x >> (4 + a))) & 1 == 0


def scores(rows, goals):
    return [mean(reward(x, g, a) for x in rows for g in goals) for a in A]


def schedule(orders, tip=None, positive=False):
    return [
        o[0]
        if i % 2 or tip is None
        else tip
        if positive
        else next(a for a in o if a != tip)
        for i, o in enumerate(orders)
    ]


def choose(actions, rewards):
    count = [2] * 4
    wins = [1] * 4
    for a, r in zip(actions, rewards, strict=True):
        count[a] += 1
        wins[a] += r
    return max(A, key=lambda a: wins[a] / count[a])


def fold(name, g, source, own):
    goals = [j for j in A if j != g]
    expected = scores(source[0] + source[1], goals)
    worst = min(A, key=expected.__getitem__)
    best = max(A, key=expected.__getitem__)
    test = scores(own[3], [g])
    rng = Random(f"eliminate/{name}/{g}")
    results = []
    for b in range(10):
        train = own[2][b * 12 : b * 12 + 12]
        for _ in range(32):
            orders = [rng.sample(A, 4) for _ in train]

            def fit(tip=None, positive=False):
                acts = schedule(orders, tip, positive)
                rs = [reward(x, goals[i % 3], acts[i]) for i, x in enumerate(train)]
                return test[choose(acts, rs)]

            results.append(
                dict(
                    solo=fit(),
                    exclude=fit(worst),
                    favor=fit(best, True),
                    placebo=mean(fit(a) for a in A if a != worst),
                )
            )
    return dict(
        **average(results),
        copy=test[best],
        ceiling=max(test),
        worst_match=test[worst] == min(test),
        best_match=test[best] == max(test),
        source_tie=len(set(expected)) < 4,
        held_tie=len(set(test)) < 4,
    )


def average(rows):
    return {k: mean(r[k] for r in rows) for k in rows[0]}


def run():
    data = load()
    names = sorted(data)
    rows = {
        s: [fold(s, g, data[names[(i + 1) % 12]], data[s]) for g in A]
        for i, s in enumerate(names)
    }
    sites = {s: average(rs) for s, rs in rows.items()}
    m = average(list(sites.values()))
    gains = {s: r["exclude"] - r["favor"] for s, r in sites.items()}
    n = sum(x > 0 for x in gains.values())
    ok = (
        m["exclude"] >= max(m[k] for k in ("favor", "solo", "placebo")) + 0.005
        and m["exclude"] > m["copy"]
        and n >= 8
        and m["worst_match"] > m["best_match"]
    )
    return dict(
        outcome="positive" if ok else "negative",
        mean=m,
        wins=n,
        gains=gains,
        complete_by_year=[sum(len(s[y]) for s in data.values()) for y in A],
        sites=sites,
        folds=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
