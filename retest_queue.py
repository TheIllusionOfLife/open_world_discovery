import json
from retest_value import mass, paths, risk, IDS, match, OPS


def allocate(rows, budget):
    gain = cost = alarms = 0
    for w, g, a in sorted(rows, key=lambda t: -t[1] / t[0]):
        take = min(w, max(0, budget - cost))
        gain += g * take / w
        cost += take
        alarms += a * take
    return tuple(round(v, 9) for v in (gain, cost, alarms))


def board(i):
    out = []
    for old, new, log in paths("queue", i):
        pop = old + new
        w = mass(old, new, log, 0.05, 0.25)
        g = risk(pop, w, None, 0.05) - min(risk(pop, w, q, 0.05) for q in IDS)
        out.append((sum(w) / len(OPS), max(0, g) / len(OPS), not match(old, log)))
    return out


def run():
    rs = [board(i) for i in range(64)]
    rows = [(w / len(rs), g / len(rs), a) for v in rs for w, g, a in v]
    budget = sum(w for w, _, a in rows if a)
    full = sum(g for _, g, _ in rows)
    return dict(
        metrics=dict(
            budget=budget,
            uniform=budget * full,
            alarm=sum(g for _, g, a in rows if a),
            ranked=allocate(rows, budget),
            full=full,
            curve={b: allocate(rows, b) for b in [0.01, 0.05, 0.1, 0.25, 0.5]},
        ),
        columns="mass gain alarm",
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
