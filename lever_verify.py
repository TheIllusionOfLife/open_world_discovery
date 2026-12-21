import json
from lever_reuse import RULES, PAIRS, value, marginal, world, means
from lever_revision import points


def vote_error(e):
    return 3 * e**2 - 2 * e**3


def prior(a, b):
    return {k: 0.6 if k == a else 0.2 if k == b else 0.2 / 12 for k in RULES}


def costs(m):
    return {k: {j: value(m, t, p) for j, p in RULES.items()} for k, t in RULES.items()}


def policy(w, c, q, e=0.1):
    def weight(k, b):
        return 1 - e if RULES[k][q] == b else e

    def best(b):
        return min(
            RULES,
            key=lambda a: round(sum(w[k] * weight(k, b) * c[k][a] for k in RULES), 13),
        )

    actions = {b: best(b) for b in "01"}
    return {k: sum(weight(k, b) * c[k][a] for b, a in actions.items()) for k in RULES}


def evaluate(m, a, b):
    w = prior(a, b)
    c = costs(m)
    plans = [policy(w, c, q) for q in range(8)]

    def risk(p):
        return sum(w[k] * p[k] for k in RULES)

    opt = min(plans, key=risk)
    q = points(a, b)[1]

    def paired(k, e):
        accept = a if RULES[k][q] == RULES[a][q] else b
        alt = b if accept == a else a
        return (1 - e) * c[k][accept] + e * c[k][alt]

    rows = {
        k: dict(
            saved=c[k][a],
            one=paired(k, 0.1),
            three=paired(k, vote_error(0.1)),
            random=sum(p[k] for p in plans) / 8,
            optimal=opt[k],
        )
        for k in RULES
    }
    return dict(
        same=rows[a],
        switch=rows[b],
        other=means([rows[k] for k in RULES if k not in [a, b]]),
        mixed={j: sum(w[k] * r[j] for k, r in rows.items()) for j in rows[a]},
    )


def trial(i, j):
    a, b = PAIRS[i // 2][:: (-1 if i % 2 else 1)]
    return evaluate(marginal(world("verify", 4 * i + j)), a, b)


def run():
    rows = [trial(i, j) for i in range(12) for j in range(4)]
    return dict(metrics={k: means([z[k] for z in rows]) for k in rows[0]}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
