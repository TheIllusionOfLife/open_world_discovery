import json
from random import Random
from collections import Counter
from statistics import mean
from transfer_learn import (
    features,
    select,
    value,
    data,
    publish,
    report,
    utility,
    interval,
)


def estimate(rows):
    n = Counter(x for x, y in rows)
    wins = Counter(x for x, y in rows if y)
    return {k: (wins[k] + 1) / (v + 2) for k, v in n.items()}


def greedy(log, r):
    def rate(j):
        z = [y for x, y in log if x == j]
        return (1 + sum(z)) / (2 + len(z))

    return max(r.sample(range(3), 3), key=rate)


def samples(j, split="bandit", n=256):
    r = Random(f"{split}/rewards/{j}")
    for i in range(n):
        q, _, a, _, p = data(i, f"{split}/train/{j}")
        s = publish(p)
        yield (
            features(a, s),
            [r.random() < v for v in q],
            q.index(0.85),
            greedy(a + s, r),
            r.randrange(3),
        )


def test(j, tables, split="bandit"):
    rows = []
    for i in range(128):
        q, _, a, b, p = data(i, f"{split}/test/{j}")
        x = features(a, publish(p))
        rows.append(
            dict(
                omit=utility(q, a),
                solo=utility(q, a + b),
                **{k: value(q, select(t, x)) for k, t in tables.items()},
            )
        )
    return {k: mean(r[k] for r in rows) for k in rows[0]}


def cohort(j):
    logs = dict(random=[], chosen=[], full=[], best=[])
    for x, y, b, a, r in samples(j):
        logs["random"].append((x[r], y[r]))
        logs["chosen"].append((x[a], y[a]))
        logs["full"].extend(zip(x, y))
        logs["best"].extend((v, k == b) for k, v in enumerate(x))
    return test(j, {k: estimate(v) for k, v in logs.items()})


if __name__ == "__main__":
    rows = [cohort(j) for j in range(32)]
    print(
        json.dumps(
            dict(
                accuracy=report(rows),
                gap95=interval([r["random"] - r["chosen"] for r in rows]),
            ),
            indent=2,
        )
    )
