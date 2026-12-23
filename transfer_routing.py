import json
from transfer_reform import (
    labs,
    learn,
    message,
    features,
    select,
    value,
    utility,
    FILTERS,
    summarize,
    report,
    interval,
)


def pool(s):
    return any(y == 0 for x, y in s)


def outcomes(q, a, b, s, table, m):
    naive = utility(q, a + s)
    corrected = value(q, select(table, features(a, s)))
    return dict(
        naive=naive,
        correct=corrected,
        omit=utility(q, a),
        solo=utility(q, a + b),
        informed=naive if m == "random" else corrected,
        random=(naive + corrected) / 2,
        route=naive if pool(s) else corrected,
        wrong=pool(s) != (m == "random"),
    )


def cohort(j):
    table = learn(j, "routing", "selected")
    return [
        summarize(
            [
                outcomes(q, a, b, message(c, m), table, m)
                for q, a, b, c, y in labs(j, "routing", "test", 128)
            ]
        )
        for m in FILTERS
    ]


def run():
    v = [cohort(j) for j in range(48)]
    avg = [summarize(x) for x in v]
    z = report(avg)
    best = max(("naive", "correct", "omit"), key=z.get)
    return dict(
        mixture=z,
        channels=[report(t) for t in zip(*v)],
        best=best,
        ci=interval([r["route"] - r[best] for r in avg]),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
