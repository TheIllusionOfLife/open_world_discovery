from collections import Counter
from statistics import mean
import json
from cycle_zoo import tasks, project, split, measure


def fit(train):
    votes = Counter()
    for b, x, y, t in train:
        for k in [(), (b,), (b, 1, x), (b, 2, y)]:
            votes[k] += 2 * t - 1
    return {k: int(v > 0) for k, v in votes.items()}


def decode(train, rows):
    model = fit(train)
    out = []
    for b, x, y, t in rows:
        base = model.get((b,), model[()])
        out.append((b, model.get((b, 1, x), base), model.get((b, 2, y), base), t))
    return out


def first(train, rows):
    model = fit(train)
    return mean(model.get((b,), model[()]) == y for b, _, _, y in rows)


def audit(train, rows):
    v = measure(decode(train, train), decode(train, rows))
    base = first(train, rows)
    return v | dict(first=base, net=v["adaptive"] - base - 0.01)


def run():
    a, b = split()
    cases = [audit(project(a, t), project(b, t)) for t in tasks()]
    return {k: mean(c[k] for c in cases) for k in cases[0]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
