from itertools import product
from math import prod
from probe_design import ABC, avg
from probe_goal import parse
from relay import main

RATES = (
    (0.5, 0.5, 0.5, 0.5),
    (0.5, 0.6, 0.95, 0.99),
    (0.8, 0.85, 0.9, 0.95),
    (0.95, 0.96, 0.98, 0.99),
)
COST = (2, 10, 24)


def joint(rates, shared):
    return min(rates, default=1) if shared else prod(rates)


def net(rates, cost, shared):
    return [round(100 * joint(rates[n:], shared) - n * cost, 6) for n in (0, 2, 4)]


def best(v):
    return v.index(max(v))


def episode(s, i, p, fee, shared):
    order = [(i + j) % 3 for j in range(3)]
    vals = net(p, fee, shared)
    model = (
        "All share a single uniform draw U. A wire passes if U is below its probability."
        if shared
        else "Independent wire errors."
    )
    opts = " ".join(f"{a}: check {2 * j}" for a, j in zip(ABC, order, strict=True))
    probs = " ".join(
        f"{a}: {100 * joint(p[2 * j :], shared):.3f}%"
        for a, j in zip(ABC, order, strict=True)
    )
    context = f"""All four wires must pass for 100 points, else 0. Pass probabilities {p}. {model} Pay {fee} points per wire checked even on failure. Checked wires always pass after repair. Check from left to right. Maximize expected reward minus fees. {opts}."""
    pay = dict(
        skip=vals[0],
        partial=vals[1],
        full=vals[2],
        uniform=avg(vals),
        best=max(vals),
        ignore=vals[best(net(p, fee, False))],
    )
    picks = {}
    for a, n in dict(
        solo="",
        finance="As accountant I compare the gain in probability times the prize to the extra fee.",
        numbers="Our calculator gives probability of winning before fees: " + probs,
    ).items():
        ans = parse(
            s.query(
                "26b", f"{i}/{a}", context + " " + n + " One letter only.", "note", 8
            )
        )
        k = order[ABC.index(ans)] if ans else 0
        picks[a] = k if ans else None
        pay[a] = vals[k]
    return dict(i=i, rates=p, fee=fee, shared=shared, net=vals, picks=picks, pay=pay)


def summary(rows):
    out = {}
    for a in rows[0]["pay"]:
        out[a] = dict(
            mean=avg(r["pay"][a] for r in rows),
            independent=avg(r["pay"][a] for r in rows if not r["shared"]),
            shared=avg(r["pay"][a] for r in rows if r["shared"]),
        )
        if a in rows[0]["picks"]:
            out[a].update(
                optimal=sum(r["pay"][a] == max(r["net"]) for r in rows),
                over=sum((r["picks"][a] or 0) > best(r["net"]) for r in rows),
                invalid=sum(r["picks"][a] is None for r in rows),
            )
    return out


def run(s):
    rows = [
        episode(s, i, *c) for i, c in enumerate(product(RATES, COST, (False, True)))
    ]
    return dict(metrics=summary(rows), records=rows)


if __name__ == "__main__":
    main(run)
