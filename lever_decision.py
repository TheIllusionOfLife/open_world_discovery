import json
from functools import lru_cache
from lever_advice import RULES, IDS, PAIRS as PAIRS, log
from lever_reuse import value, world, marginal, means, read

GRID = (0.5, 0.65, 0.8, 0.95, 1)
FEE = 1 / 32


def weights(pop, sig, p):
    if len(pop) == 2 and pop[0][0] != pop[1][0] and sig in ("E", "Q"):
        return [p if k[0] == sig else 1 - p for k in pop]
    return [1 / len(pop)] * len(pop)


def prob(k, q, b):
    return 1 if q is None else (0.9 if RULES[k][q] == b else 0.1)


def decide(pop, sig, p, m):
    w = weights(pop, sig, p)
    if len(pop) == 1:
        return None, list(pop)
    c = {a: [value(m, RULES[k], RULES[a]) for k in pop] for a in pop}

    def design(q):
        actions = []
        loss = FEE if q is not None else 0
        for bit in "01" if q is not None else "-":
            v = [u * prob(k, q, bit) for u, k in zip(w, pop)]
            errs = {a: sum(x * y for x, y in zip(v, c[a])) for a in pop}
            best = min(pop, key=lambda a: round(errs[a], 12))
            actions.append(best)
            loss += errs[best]
        return round(loss, 12), q, actions

    queries = [None] + [j for j in range(8) if len({RULES[k][j] for k in pop}) > 1]
    _, q, actions = min(map(design, queries), key=lambda z: z[0])
    return q, actions


@lru_cache(maxsize=16384)
def result(stage, ids, k, sig, p):
    m = marginal(world(stage, sum(1 << j for j in ids)))
    pop = tuple(a for a in RULES if log(a, ids) == log(k, ids))
    q, out = decide(pop, sig, p, m)
    risk = sum(
        prob(k, q, str(i)) * value(m, RULES[k], RULES[a]) for i, a in enumerate(out)
    )
    return dict(loss=risk + FEE * (q is not None), verify=int(q is not None), risk=risk)


def winner(z):
    return min(z, key=lambda p: (round(z[p], 7), p))


def run():
    notes = read("stories")["records"]
    rows = {
        p: [
            result("decision", IDS, k, sig, p)
            for k in RULES
            for r in notes
            if r["k"] == k[0]
            for sig in r["replies"]
        ]
        for p in GRID
    }
    metrics = {p: means(v) for p, v in rows.items()}
    return dict(
        metrics=metrics,
        selected=winner({p: v["loss"] for p, v in metrics.items()}),
        by_rule={
            p: {k: means(v[12 * j : 12 * (j + 1)]) for j, k in enumerate(RULES)}
            for p, v in rows.items()
        },
    )


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
