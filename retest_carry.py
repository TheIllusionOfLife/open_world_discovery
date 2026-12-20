import json
from itertools import permutations
from functools import cache
from retest_alarm import world, known, PATHS, trace, weight, aggregate
from retest_value import counts
from retest_ambiguity import group
from retest_invent import read, CASES
from retest_roles import bits, fill
from retest_rotate import PANEL, target


@cache
def cards():
    out = []
    for src, items in [("protect", CASES), ("rotate", PANEL)]:
        data = read(src)["records"]
        for i in range(2):
            for j, (r, h) in enumerate(items):
                truth = fill(r, h, bits(i)[j]) if src == "protect" else target(i, j)
                choices = {
                    k: [data[k][i][j]] for k in ["self", "mechanic", "clerk", "tester"]
                }
                out.append(
                    dict(
                        **choices,
                        decoder=[truth],
                        pair=[fill(r, h, b) for b in range(2)],
                        old=[],
                    )
                )
    return out


def compose(a, b, rule):
    return "".join(rule[2 * int(x) + int(y)] for x, y in zip(a, b, strict=True))


def distribution(old, tables, u):
    if not tables:
        return old, [1 / len(old)] * len(old)
    rows = [compose(a, b, t) for t in tables for a, b in permutations(old, 2)]
    return old + rows, [(1 - u) / len(old)] * len(old) + [u / len(rows)] * len(rows)


def update(p, w, log, e):
    return [v * weight(r, log, e) for r, v in zip(p, w, strict=True)]


def predict(p, w):
    return tuple(int(y > x + 1e-14) for x, y in counts(p, w))


def error(pred, ct):
    return sum(pair[1 - b] for b, pair in zip(pred, ct, strict=True)) / 3


def device(stage, i, choices, e=0.05, u=0.25, *, truth=None, design=None):
    m, y = world(stage, i)
    old = known(m + y)
    logs = [trace(m, y, z) for z in PATHS]
    true, _ = distribution(old, truth or choices["decoder"], u)
    groups = (old, true[len(old) :])
    risks = [
        [
            list(counts(pop, update(pop, [1 / len(pop)] * len(pop), log, e)))
            for log in logs
        ]
        for pop in groups
    ]

    def arm(tables):
        a, b = design or (e, u)
        p, w = distribution(old, tables, b)
        pred = [predict(p, update(p, w, log, a)) for log in logs]
        x, y = [sum(error(t, v) for t, v in zip(pred, z)) for z in risks]
        return [x, y, x * (1 - u) + u * y]

    return {k: arm(t) for k, t in choices.items()}


def run():
    rows = [device("carry-table", i, cards()[i % 32]) for i in range(128)]
    return dict(
        columns="known composite mixed",
        metrics={
            src + kind: aggregate(
                [
                    r
                    for i, r in enumerate(rows)
                    if i % 32 // 16 == idx
                    and (not kind or cards()[i % 32]["decoder"][0] in group("both"))
                ]
            )
            for idx, src in enumerate(["protect", "rotate"])
            for kind in ["", "_both"]
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
