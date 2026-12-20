from math import prod
from statistics import mean
from cycle_practice import groups, freeze, log, accuracy, TABLES
from cycle_replay import evaluate
from cycle_address import detail
from relay import main


def estimate(events, truth):
    weights = {p: prod(y if p[b] == a else 0.5 for b, a, y in events) for p in TABLES}
    if not max(weights.values()):
        raise ValueError("contradiction")
    return mean(
        accuracy(truth, p) for p, w in weights.items() if w == max(weights.values())
    )


def run(s):
    cases = []
    for g in groups():
        for b in (0, 1):
            c = freeze(s, g, b, log(g["archive"]))
            cases.append(
                c | dict(estimate=estimate(g["archive"] + g["own"][b], g["truth"]))
            )
    return dict(
        estimate=mean(c["estimate"] for c in cases), detail=detail(cases)
    ) | evaluate(cases, "replay", "address", "practice")


if __name__ == "__main__":
    main(run)
