import json
from retest_outside import cards, expand, hidden, outside, device, aggregate
from retest_alarm import avg


def prior(t):
    return t["pair"] * 2 + expand(t["pair"])


def select(t, q, b):
    return [r for r in prior(t) if r[q] == b]


def blend(a, b, f):
    return {k: round((1 - f) * v[-1] + f * b[k][-1], 8) for k, v in a.items()}


def evaluate(i, bad):
    t = cards()[i % 32]
    r = outside(t)[i // 32] if bad else t["decoder"][0]
    h = hidden(t["pair"])
    qs = [j for j in range(4) if j != h] + [h]
    arms = {j: select(t, j, r[j]) for j in qs}
    z = device("inspect", i, arms | {"none": prior(t)}, truth=[r])

    def mean(ids):
        return list(map(avg, zip(*(z[j] for j in ids))))

    return dict(
        none=z["none"],
        missing=z[h],
        first=z[qs[0]],
        repeat=mean(qs[:-1]),
        random=mean(qs),
    )


def run():
    rows = [[evaluate(i, bad) for i in range(96)] for bad in [False, True]]
    a, b = map(aggregate, rows)
    return dict(
        metrics={f: blend(a, b, f) for f in [0, 0.25, 0.5, 1]},
        columns="known composite mixed",
        clean=a,
        outside=b,
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
