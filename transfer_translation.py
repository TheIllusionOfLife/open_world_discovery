import json
from math import log
from statistics import mean
from transfer_community import optimal
from transfer_reference import Random, PERMS, practice, preferred, interval, report


def mapping(wiring, rotation):
    return tuple(wiring.index((j + rotation) % 4) for j in range(4))


def local(r, best):
    extra = r.sample(range(4), 2)

    def read(j, n):
        return (sum(r.random() < (0.9 if j == best else 0.55) for _ in range(n)), n)

    return [read(j, 1 + int(j in extra)) for j in range(4)]


def fit(advice, history):
    # Relative log likelihood against every instrument being low.
    def weight(m):
        wins = losses = 0
        for a, y in zip(advice, history, strict=True):
            w, n = y[m[a]]
            wins += w
            losses += n - w
        return wins * log(0.9 / 0.55) + losses * log(0.1 / 0.45)

    values = list(map(weight, PERMS))
    top = max(values)
    return [m for m, v in zip(PERMS, values) if v == top]


def score(maps, advice, truth):
    return mean(
        0.9 if m[a] == g else 0.55
        for m in maps
        for a, g in zip(advice, truth, strict=True)
    )


def experiment(i):
    r = Random(f"translation/{i}")
    best = [r.randrange(4) for _ in range(18)]
    advice = [
        preferred(practice(r, [0.9 if j == g else 0.55 for j in range(4)], 4))
        for g in best
    ]
    out = []
    for lab in range(8):
        m = mapping(r.sample(range(4), 4), r.randrange(1, 4) if lab >= 6 else 0)
        history = [local(r, m[g]) for g in best[:6]]
        paired = fit(advice[:6], history)
        shuffled = fit(r.sample(advice[:6], 6), history)
        truth = [m[g] for g in best[6:]]
        out.append([score(x, advice[6:], truth) for x in (paired, shuffled, [m])])
    return {
        group + "_" + key: mean(row[j] for row in panel)
        for group, panel in [
            ("pooled", out),
            ("shifted", out[6:]),
            ("ordinary", out[:6]),
        ]
        for j, key in enumerate(("paired", "shuffled", "known"))
    }


def run():
    rows = [experiment(i) for i in range(2048)]
    solo = optimal(6)
    return dict(
        accuracy=report(rows),
        solo=100 * solo,
        ci95={
            group + "_vs_" + arm: interval(
                [
                    x[group + "_paired"]
                    - (solo if arm == "solo" else x[group + "_shuffled"])
                    for x in rows
                ]
            )
            for group in ("pooled", "shifted", "ordinary")
            for arm in ("solo", "shuffled")
        },
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
