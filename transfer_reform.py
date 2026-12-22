import json
from random import Random
from statistics import mean
from transfer_bandit import (
    data,
    estimate,
    features,
    select,
    value,
    publish,
    utility,
    report,
    interval,
    greedy,
)

FILTERS = ("selected", "random")


def labs(j, seed, phase, n):
    for i in range(n):
        q, _, a, b, c = data(i, f"{seed}/{j}/{phase}")
        r = Random(f"{seed}/{j}/{phase}/reward/{i}")
        yield q, a, b, c, [r.random() < v for v in q]


def message(c, m):
    return c[:12] if m == "random" else publish(c)


def learn(j, seed, m, n=256):
    r = Random(f"{seed}/ties/{j}")
    logs = []
    for q, a, b, c, y in labs(j, seed, "train", n):
        s = message(c, m)
        k = greedy(a + s, r)
        logs.append((features(a, s)[k], y[k]))
    return estimate(logs)


def summarize(rows):
    return {k: mean(d[k] for d in rows) for k in rows[0]}


def cohort(j):
    tables = {m: learn(j, "reform", m) for m in FILTERS}
    rows = []
    for q, a, b, c, y in labs(j, "reform", "test", 128):
        d = dict(omit=utility(q, a), solo=utility(q, a + b))
        for m in FILTERS:
            s = message(c, m)
            d["naive_" + m] = utility(q, a + s)
            for k, t in tables.items():
                d[k + "_" + m] = value(q, select(t, features(a, s)))
        rows.append(d)
    return summarize(rows)


if __name__ == "__main__":
    rows = [cohort(j) for j in range(48)]
    print(
        json.dumps(
            dict(
                accuracy=report(rows),
                gap95=interval([r["selected_random"] - r["omit"] for r in rows]),
            ),
            indent=2,
        )
    )
