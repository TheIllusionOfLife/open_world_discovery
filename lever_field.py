import json
from probe_field import DOMAINS, split
from itertools import combinations
from statistics import median
from functools import cache
from lever_branch import avg


def cut(xs):
    items = sorted(set(xs))
    if len(items) < 2:
        return None
    vals = [(a + b) / 2 for a, b in zip(items, items[1:])]
    return min(vals, key=lambda v: abs(2 * sum(x > v for x in xs) - len(xs)))


def encode(train, groups):
    cuts = [cut(col) for col in zip(*(x for _, x, _ in train))]
    y0 = median(y for _, x, y in train)
    return [
        [
            (
                tuple(int(a is not None and x[j] > a) for j, a in enumerate(cuts)),
                int(y > y0),
            )
            for _, x, y in rows
        ]
        for rows in groups
    ]


@cache
def parts(k):
    groups = split(k)
    return encode(groups[0], groups)


def index(x, ids):
    return int("".join(str(x[i]) for i in ids), 2)


def fit(train, ids):
    count = [0] * (2 ** len(ids))
    for x, y in train:
        count[index(x, ids)] += 2 * y - 1
    return "".join(str(int(v > 0)) for v in count)


def predict(x, t, ids):
    return int(t[index(x, ids)])


def stats(data, ids):
    t = fit(data[0], ids)
    a, *test = [avg(predict(x, t, ids) != y for x, y in rows) for rows in data]
    return dict(
        ids=ids,
        table=t,
        train=a,
        test=test,
        mean=avg(test),
        loss=round(avg(test) + 0.02 * (len(ids) - 1), 7),
    )


@cache
def menu(k, n):
    data = parts(k)
    return [stats(data, c) for c in combinations(range(len(data[0][0][0])), n)]


def evaluate(k, n):
    rows = menu(k, n)
    best = min(rows, key=lambda r: r["train"])
    return dict(
        best=best,
        random=avg(r["loss"] for r in rows),
        random_error=avg(r["mean"] for r in rows),
    )


def run():
    return dict(
        metrics={k: {n: evaluate(k, n) for n in range(1, 4)} for k in DOMAINS},
        rates={k: [avg(y for x, y in rows) for rows in parts(k)] for k in DOMAINS},
        records={k: [menu(k, n) for n in range(1, 4)] for k in DOMAINS},
    )


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
