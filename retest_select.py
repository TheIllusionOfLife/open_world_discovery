import json
from retest_trade import (
    cards,
    hidden,
    select,
    model,
    prior,
    outside,
    policy,
    evaluate,
    choose,
    IDS,
    aggregate,
)
from retest_carry import world, known, trace, PATHS, update
from retest_hedge import BASE, MID


def arms(t):
    h = hidden(t["pair"])
    signals = {
        k: (select(t, h, t[k][0][h]), BASE) for k in ["self", "tester", "decoder"]
    }
    return dict(
        old=([], BASE),
        pair=(t["pair"], BASE),
        prior=(prior(t), BASE),
        mid=(prior(t), MID),
        **signals,
    )


def panel(stage, i, t, e=0.05, u=0.25):
    m, y = world(stage, i)
    old = known(m + y)
    truth = 3 * t["decoder"] + outside(t)
    groups = [(old, [1 / 8] * 8), model(old, truth, 1)]
    logs = [trace(m, y, z) for z in PATHS]
    samples = [[(p, update(p, w, log, e)) for p, w in groups] for log in logs]

    def evaluate_arm(tables, design):
        err = [0.0, 0.0]
        a, b = design
        p, w = model(old, tables, b)
        for log, pops in zip(logs, samples):
            v = update(p, w, log, a)
            q = choose(p, v, IDS, a)
            act = policy(p, v, q, a)
            for j, (r, c) in enumerate(pops):
                err[j] += evaluate(r, c, q, e, act)
        return [*err, (1 - u) * err[0] + u * err[1]]

    return {k: evaluate_arm(*v) for k, v in arms(t).items()}


def select_control(z):
    ok = [k for k in ("pair", "prior", "mid") if z[k][0] <= z["old"][0] + 0.01]
    return min(ok, key=lambda k: z[k][-1]) if ok else "old"


def report(rows):
    return dict(
        all=aggregate(rows),
        first=aggregate([v for i, v in enumerate(rows) if i % 32 < 16]),
        second=aggregate([v for i, v in enumerate(rows) if i % 32 >= 16]),
    )


def run():
    rows = [panel("select-retest", i, t) for i, t in enumerate(cards())]
    z = report(rows)
    return dict(
        columns="known composite mixed",
        control=select_control(z["all"]),
        metrics=z,
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
