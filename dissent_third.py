import json
from statistics import mean
from functools import cache
from dissent_handoff import PAIRS, ALL, space, eval_plan, read, avg


def errors(z):
    return sum(min(a, len(z) - a) for a in (sum(i in x for x in z) for i in ALL))


def after(z, i):
    return sum(errors([x for x in z if (i in x) == b]) for b in (False, True))


@cache
def evaluate(ids, i):
    return after([space(0)[j] for j in ids], i)


def extend(q):
    blocks = {}
    for j, t in enumerate(space(0)):
        blocks.setdefault(tuple(a in t for a in q), []).append(j)
    fixed = dict.fromkeys(sorted(ALL - {0, *q}), 0)
    base = bal = opt = 0
    for ids in blocks.values():
        z = [space(0)[j] for j in ids]
        base += errors(z)
        imbalance = {i: abs(len(z) - 2 * sum(i in x for x in z)) for i in fixed}
        v = {i: evaluate(tuple(ids), i) for i in fixed}
        opt += min(v.values())
        bal += mean(v[i] for i in fixed if imbalance[i] == min(imbalance.values()))
        for i in fixed:
            fixed[i] += v[i]
    vals = dict(
        base=base,
        random=mean(fixed.values()),
        balance=bal,
        fixed=min(fixed.values()),
        adaptive=opt,
    )
    if abs(base / 864 - eval_plan(0, q)[0]) > 1e-6:
        raise ValueError("baseline")
    return {a: round(v / 864, 9) for a, v in vals.items()}


def report(rows):
    m = {a: avg(r[a] for r in rows) for a in rows[0]}
    return m | dict(
        recovered=round((m["base"] - m["balance"]) / (m["base"] - m["adaptive"]), 5)
    )


def run():
    rows = [dict(plan=q, metrics=extend(q)) for q in PAIRS]
    rs = read("handoff")["records"]
    trials = {a: [extend(tuple(r["plans"][a])) for r in rs] for a in rs[0]["plans"]}
    return dict(
        all=report([r["metrics"] for r in rows]),
        metrics={a: report(v) for a, v in trials.items()},
        trials=trials,
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
