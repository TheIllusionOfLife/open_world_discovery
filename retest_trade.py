import json
from retest_inspect import (
    prior,
    select,
    cards,
    hidden,
    outside,
    device as device,
    aggregate,
)
from retest_carry import (
    known,
    world,
    distribution,
    PATHS,
    trace,
    update,
    predict,
    error,
)
from retest_value import choose, risk, IDS, branches, counts
from collections import defaultdict


def compress(p, w):
    d = defaultdict(float)
    for r, a in zip(p, w, strict=True):
        d[r] += a
    return list(d), list(d.values())


def model(old, tables, u):
    return compress(*distribution(old, tables, u))


def policy(p, w, q, e):
    return [predict(p, v) for v in branches(p, w, q, e)]


def evaluate(p, w, q, e, actions):
    return sum(
        error(pred, counts(p, v))
        for pred, v in zip(actions, branches(p, w, q, e), strict=True)
    )


def study(stage, i, t, bad):
    m, y = world(stage, i)
    old = known(m + y)
    h = hidden(t["pair"])
    e, u = 0.05, 0.25
    p, w = model(old, prior(t), u)
    hints = {b: model(old, select(t, h, b), u) for b in "01"}
    true = outside(t) if bad else t["decoder"]
    groups = [(old, [1 / 8] * 8), model(old, true, 1)]
    results = {
        k: [0.0, 0.0] for k in ["none", "hint", "sensor", "joint", "choose_hint"]
    }
    for z in PATHS:
        log = trace(m, y, z)
        a = update(p, w, log, e)
        q = choose(p, a, IDS, e)
        fixed = policy(p, a, None, e)
        sense = policy(p, a, q, e)
        loss = 0
        for b, (r, v) in hints.items():
            c = update(r, v, log, e)
            loss += risk(r, c, None, e) / 2
            if b == true[0][h]:
                hint = policy(r, c, None, e)
        take = loss < risk(p, a, q, e) - 1e-14
        for j, (r, v) in enumerate(groups):
            b = update(r, v, log, e)
            x = evaluate(r, b, None, e, fixed)
            y0 = evaluate(r, b, None, e, hint)
            y1 = evaluate(r, b, q, e, sense)
            for k, s in zip(results, [x, y0, y1, y0 if take else y1, take * sum(b)]):
                results[k][j] += s
    return {k: [x, y, (1 - u) * x + u * y] for k, (x, y) in results.items()}


def run():
    rows = [study("trade", i % 32, cards()[i % 32], i >= 32) for i in range(64)]
    return dict(
        columns="known composite mixed",
        metrics=dict(
            all=aggregate(rows),
            clean=aggregate(rows[:32]),
            outside=aggregate(rows[32:]),
        ),
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
