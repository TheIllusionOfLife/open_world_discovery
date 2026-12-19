"""Diagnose falsification versus identifiability using a small enumerator."""

from functools import lru_cache
from statistics import mean
from itertools import combinations, product
import json
from frontier_consult import ROOT
from frontier_induce import INIT, BUNDLES, score, outputs

GRID = list(product(range(1, 7), repeat=2))


def signature(p):
    return tuple(outputs(p, GRID))


@lru_cache(None)
def library():
    atoms = ["x", "y", "1", "x*x", "y*y", "x*y", "min(x,y)", "max(x,y)"]

    def scale(n, x):
        return x if n == 1 else f"{n}*{x}"

    terms = [scale(n, a) for n in range(1, 6) for a in atoms]
    forms = terms + [
        scale(n, a) + op + scale(m, b)
        for a, b in combinations(atoms, 2)
        for n, m, op in product(range(1, 6), range(1, 6), "+-")
    ]
    unique = {}
    for x in sorted(forms, key=lambda p: (len(p), p)):
        unique.setdefault(signature(x), x)
    return {x: k for k, x in unique.items()}


def data(t, j):
    pts = INIT + BUNDLES[j]
    return dict(zip(pts, outputs(t, pts), strict=True))


def fit(d):
    observed = [(GRID.index(p), v) for p, v in d.items()]
    return [p for p, s in library().items() if all(s[i] == v for i, v in observed)]


def solve(d, parent):
    if parent and outputs(parent, d) == list(d.values()):
        return parent
    return next(iter(fit(d)), None)


def run():
    trials = json.loads((ROOT / "frontier_induce.json").read_text())["result"]["trials"]
    for r in trials:
        t = r["truth"]
        d = data(t, r["batch"])
        p = solve(d, r["law"])
        q = solve(d, None)
        r.update(
            candidates=len(fit(d)),
            child=p,
            solver=q,
            repaired=score(p, t),
            alone=score(q, t),
            retained=p == r["law"],
        )
    return dict(
        size=len(library()),
        summary={
            a: {
                k: mean(r[k] for r in trials if r["arm"] == a)
                for k in ("accuracy", "repaired", "alone", "candidates", "retained")
            }
            for a in ("active", "diagonal", "spread")
        },
        trials=trials,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
