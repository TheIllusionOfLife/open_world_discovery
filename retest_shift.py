import json
from retest_value import mass, paths, risk, IDS, match, OPS, branches, counts, choose
from itertools import product


def actual(pop, w, true, q, e, t):
    s = 0
    for a, b in zip(branches(pop, w, q, e), branches(pop, true, q, t), strict=True):
        for (x, y), (u, v) in zip(counts(pop, a), counts(pop, b)):
            s += u if y > x + 1e-14 else v
    return s / 3


def compare(rows):
    budget = sum(w for _, w, _, a in rows if a)
    left = budget
    g = harm = 0
    for score, w, d, a in sorted(rows, key=lambda r: -r[0]):
        cost = min(w, left)
        g += d * cost / w
        harm += cost * (d < -1e-14)
        left -= cost
    return dict(
        budget=budget,
        rank=g,
        harm_mass=harm,
        alarm=sum(d for _, _, d, a in rows if a),
        uniform=budget * sum(d for _, _, d, _ in rows),
    )


def run():
    settings = list(product([0.01, 0.05, 0.2], [0.05, 0.25, 0.7]))
    data = {z: [] for z in settings}
    n = 32
    for i in range(n):
        for old, new, log in paths("shift", i):
            p = old + new
            w = mass(old, new, log, 0.05, 0.25)
            q = choose(p, w, IDS, 0.05)
            score = (risk(p, w, None, 0.05) - risk(p, w, q, 0.05)) / sum(w)
            for t, u in settings:
                b = [v / (n * len(OPS)) for v in mass(old, new, log, t, u)]
                delta = actual(p, w, b, None, 0.05, t) - actual(p, w, b, q, 0.05, t)
                data[t, u].append((score, sum(b), delta, not match(old, log)))
    return dict(metrics={f"{t}/{u}": compare(rows) for (t, u), rows in data.items()})


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
