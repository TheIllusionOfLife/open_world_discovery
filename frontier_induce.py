"""Active equation induction. The scientist never sees the generator or candidate list."""

from itertools import product
from random import Random
from statistics import mean
from frontier_formula import term
from relay import main

INIT = ((1, 1), (2, 2))
BUNDLES = (((3, 3), (4, 4), (5, 5)), ((1, 2), (1, 3), (1, 4)), ((2, 1), (1, 5), (4, 2)))
TEST = sorted(set(product(range(1, 7), repeat=2)).difference(INIT, *BUNDLES))
PRACTICE = ["2*x+y", "x+2*y", "3*x+y", "x+3*y", "4*x+y", "x+4*y"]


def formula(raw):
    if not raw:
        return None
    p = raw.splitlines()[0].strip().strip("`")
    try:
        for x, y in product(range(1, 7), repeat=2):
            term(p, x, y)
    except ValueError:
        return None
    return p


def outputs(p, points):
    return [term(p, x, y) for x, y in points]


def score(p, t):
    if p is None:
        return 0
    return mean(x == y for x, y in zip(outputs(p, TEST), outputs(t, TEST), strict=True))


def matches(t, points):
    return sum(outputs(t, INIT + points) == outputs(p, INIT + points) for p in PRACTICE)


def observe(t, points):
    return " ".join(f"({x},{y})->{term(t, x, y)}" for x, y in points)


def discover(s, key, t, seed, note="", fixed=None):
    order = Random(seed).sample(range(3), 3)
    start = observe(t, INIT)
    msg = f"Unknown integer law of x,y. Initial data {start}. Notebook: {note}"
    menu = "\n".join(f"{a} {BUNDLES[j]}" for a, j in zip("ABC", order, strict=True))
    a = s.query(
        "26b",
        key + "/pick",
        msg
        + "\nPick the most revealing next experiment batch.\n"
        + menu
        + "\nReply A, B or C.",
        "json",
    )
    if a is None:
        raise ValueError("no choice")
    j = order["ABC".index(a)] if fixed is None else fixed
    data = observe(t, BUNDLES[j])
    q = (
        msg
        + f"\nNew measurements: {data}. Infer the simplest exact expression. Use x,y, integers 0 through 24, + - * / min(x,y) max(x,y). Output ONLY one Python expression, no assignment, no explanation or backticks."
    )
    p = formula(s.query("26b", key + "/write", q, "note", 48))
    return dict(
        proposed=order["ABC".index(a)],
        batch=j,
        measurements=start + " " + data,
        law=p,
        truth=t,
    )


def run(s):
    trials = [
        discover(s, f"{i}/{k}", t, i, "", j) | dict(arm=k, block=i)
        for i, t in enumerate(PRACTICE)
        for k, j in [("active", None), ("diagonal", 0), ("spread", 2)]
    ]
    for r in trials:
        r.update(
            accuracy=score(r["law"], r["truth"]),
            consistent=matches(r["truth"], BUNDLES[r["batch"]]),
        )
    return dict(
        summary={
            k: dict(
                accuracy=mean(r["accuracy"] for r in trials if r["arm"] == k),
                perfect=sum(r["accuracy"] == 1 for r in trials if r["arm"] == k),
            )
            for k in ("active", "diagonal", "spread")
        },
        trials=trials,
    )


if __name__ == "__main__":
    main(run)
