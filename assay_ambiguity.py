"""Which information should survive a tie in the instructor's experiments?"""

import json
from random import Random
from statistics import median, mean
from assay_spectrum import A, GOALS, OFFSETS, GRID, score, profiles, greedy, spectra


def roles(i):
    x = profiles()
    return tuple(x[18 * j : 18 * (j + 1)] for j in [(i + k) % 4 for k in range(4)])


def bits(ref, rows):
    cuts = list(map(median, zip(*ref)))
    return [tuple(x >= c for x, c in zip(row, cuts, strict=True)) for row in rows]


def tied(peer, t):
    hit = [score(peer, t, a) for a in A]
    return [a for a in A if hit[a] == max(hit)]


def messages(options, seed):
    rng = Random(seed)
    first = rng.choice(options)
    alt = [x for x in options if x != first] or options
    return dict(
        repeat=(first, first),
        replace=(first, rng.choice(options)),
        set=(first, rng.choice(alt)),
        low=(min(options),) * 2,
    )


def practice(peer, train, t, seed):
    rng = Random(seed)
    log = {name: [] for name in ("repeat", "replace", "set", "low", "solo")}
    distinct = {}
    for j, g in enumerate(k for k in GOALS if k != t):
        offers = messages(tied(peer, g), f"message/{seed}/{g}")
        for name, p in offers.items():
            distinct[name] = distinct.get(name, 0) + int(p[0] != p[1])
        for i, r in enumerate(train):
            random = rng.randrange(4)
            for name in log:
                a = random if name == "solo" or (i + j) % 2 else offers[name][i // 2]
                log[name].append((a, r[g] == r[g + OFFSETS[a]]))
    return {k: greedy(v) for k, v in log.items()}, distinct


def evaluate(i, t):
    test, ref, peer, train = roles(i)
    test, peer, train = [bits(ref, p) for p in (test, peer, train)]
    hits = [score(test, t, a) for a in A]
    runs = [
        practice(peer, train[4 * b : 4 * b + 4], t, f"ambiguity/{i}/{t}/{b}/{j}")
        for b in range(4)
        for j in range(32)
    ]
    acc = {k: mean(hits[p[k]] for p, _ in runs) for k in runs[0][0]}
    acc["upper"] = hits[2]
    return dict(
        fold=i,
        hz=GRID[t],
        accuracy=acc,
        ties=[len(tied(peer, g)) for g in GOALS if g != t],
        different={k: mean(d[k] / 2 for _, d in runs) for k in runs[0][1]},
    )


def run():
    rows = [evaluate(i, t) for i in range(4) for t in GOALS]
    acc = [r["accuracy"] for r in rows]
    overall = {k: mean(x[k] for x in acc) for k in acc[0]}
    losses = {k: sum(x[k] < x["solo"] for x in acc) for k in overall}
    delta = {k: overall["set"] - v for k, v in overall.items()}
    ok = (
        delta["repeat"] >= 0.01
        and delta["replace"] >= 0.005
        and delta["solo"] >= 0
        and losses["set"] < losses["repeat"]
    )
    return dict(
        outcome="positive" if ok else "negative",
        accuracy=overall,
        gains=delta,
        losses=losses,
        tied_fraction=mean(n > 1 for r in rows for n in r["ties"]),
        different={
            k: mean(r["different"][k] for r in rows) for k in rows[0]["different"]
        },
        missing_by_reason=dict(
            incomplete_spectra=len(spectra()) - len(profiles()), invalid_decision=0
        ),
        rows=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
