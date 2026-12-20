from itertools import combinations
from random import Random
from functools import cache
from probe_invent import GATES, PAIRS, HELD, POOL, forecasts, plan, avg
from relay import main

ALL = list(combinations(range(16), 3))
NAMES = ["".join(p) for p in PAIRS]


@cache
def partition(g):
    sets = list(combinations(range(10), 6))
    Random(f"practice/{g}").shuffle(sets)
    return tuple(sets[:12]), tuple(sets[12:])


@cache
def library(g):
    return [forecasts(g, x) for x in POOL], [forecasts(g, x) for x in HELD]


def signatures(g, p):
    tests, _ = library(g)
    return [
        tuple(t[j] for t in (tests[k] for k in p if k is not None)) for j in range(10)
    ]


@cache
def block_loss(g, ids):
    _, future = library(g)
    n = len(ids)
    return (
        100
        * sum((z := sum(c[j] for j in ids)) * (n - z) / n for c in future)
        / len(future)
    )


def loss(g, p, sets):
    sig = signatures(g, p)
    total = 0
    for ids in sets:
        groups = {}
        for j in ids:
            groups.setdefault(sig[j], []).append(j)
        total += sum(block_loss(g, tuple(v)) for v in groups.values()) / len(ids)
    return round(total / len(sets), 6)


def collision(g, p):
    sig = signatures(g, p)
    for ids in partition(g)[0]:
        for i, j in combinations(ids, 2):
            if sig[i] == sig[j]:
                return NAMES[i] + " and " + NAMES[j]
    return None


def fmt(p):
    return " ".join(f"{j:04b}" if j is not None else "?" for j in p)


def propose(s, key, g, history):
    msg = f"""Design three tests of a {g} gate wired to an unknown pair among ABCDE. Set ABCD. E is 1 for odd count of ones in ABCD, else 0. Predict later settings where E reverses. Avoid identical responses for different pairs. Improve on previous plans. Lower loss wins.
{history}
Only three four-bit strings separated by spaces."""
    return plan(s.query("26b", key, msg, "note", 32))


def report(g, p, arm):
    v = loss(g, p, partition(g)[0])
    line = fmt(p)
    if arm != "history":
        line += f" loss {(25 - v if arm == 'reverse' else v):.3f}"
    if arm == "example":
        line += f" indistinguishable: {collision(g, p)}"
    return line


def evaluate(g, ps):
    train, test = partition(g)
    fit = [loss(g, p, train) for p in ps]
    chosen = fit.index(min(fit))
    out = [loss(g, p, test) for p in ps]
    return dict(
        plans=ps, train=fit, held=out, chosen=chosen, selected=out[chosen], last=out[-1]
    )


def run(s):
    arms = ("history", "score", "reverse", "example")
    records = {}
    summary = {}
    for g in GATES:
        first = propose(s, g, g, "")
        results = {}
        for arm in arms:
            ps = [first]
            for j in range(5):
                context = "\n".join(report(g, p, arm) for p in ps)
                ps.append(propose(s, f"{g}/{arm}/{j}", g, context))
            results[arm] = evaluate(g, ps)
        records[g] = results
        baseline = [loss(g, p, partition(g)[1]) for p in ALL]
        summary[g] = dict(
            initial=results["score"]["held"][0],
            uniform=avg(baseline),
            best=min(baseline),
            **{a: t["selected"] for a, t in results.items()},
        )
    return dict(
        summary=summary,
        selected={a: avg(t[a] for t in summary.values()) for a in summary["AND"]},
        last={a: avg(r[a]["last"] for r in records.values()) for a in arms},
        records=records,
    )


if __name__ == "__main__":
    main(run)
