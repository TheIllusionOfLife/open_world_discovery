import json
from random import Random
from collections import Counter
from statistics import mean
from transfer_exposure import data, publish, report, interval, utility
from transfer_denominator import value, posterior, counts


def features(a, p):
    return list(zip(counts(a)[0], *counts(p)))


def train(examples):
    total = Counter()
    wins = Counter()
    for x, b in examples:
        total.update(x)
        wins[x[b]] += 1
    return {k: (wins[k] + 1) / (v + 2) for k, v in total.items()}


def select(table, x):
    return [table.get(k, 0.5) for k in x]


def cohort(j):
    examples = []
    for i in range(128):
        q, _, a, _, p = data(i, f"learn/train/{j}")
        examples.append((features(a, publish(p)), q.index(0.85)))
    labels = [b for x, b in examples]
    Random(j).shuffle(labels)
    real = train(examples)
    sham = train([(x, b) for (x, _), b in zip(examples, labels)])
    out = []
    for i in range(128):
        q, _, a, b, p = data(i, f"learn/test/{j}")
        s = publish(p)
        x = features(a, s)
        out.append(
            dict(
                real=value(q, select(real, x)),
                sham=value(q, select(sham, x)),
                oracle=value(q, posterior(a, counts(s), None)),
                omit=utility(q, a),
                naive=utility(q, a + s),
                solo=utility(q, a + b),
            )
        )
    return {k: mean(r[k] for r in out) for k in out[0]}


if __name__ == "__main__":
    rows = [cohort(j) for j in range(32)]
    print(
        json.dumps(
            dict(
                accuracy=report(rows),
                gap95=interval([r["real"] - r["sham"] for r in rows]),
            ),
            indent=2,
        )
    )
