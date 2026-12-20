from itertools import combinations
from random import Random
import re
from probe_gates import GATES, forecasts
from probe_design import GRID, avg, risk
from relay import main

POOL = [(*x, sum(x) % 2) for x in GRID]
HELD = [(*x, 1 - sum(x) % 2) for x in GRID]
PAIRS = list(combinations("ABCDE", 2))
ENGINEER = "I design codes. Aim for a distinct sequence of output bits for every possible pair."


def plan(raw):
    tokens = raw.replace(",", " ").split()
    return [
        int(x, 2) if re.fullmatch("[01]{4}", x) else None
        for x in (tokens + [""] * 3)[:3]
    ]


def unique(ts, n):
    sig = [tuple(t[i] for t in ts) for i in range(n)]
    return avg(int(sig.count(x) == 1) for x in sig)


def world(g, i, seed="invent"):
    ids = Random(f"{seed}/{g}/{i}").sample(range(10), 6)

    def encode(x):
        v = forecasts(g, x)
        return tuple(v[j] for j in ids)

    return dict(
        g=g,
        pairs=["".join(PAIRS[j]) for j in ids],
        tests=list(map(encode, POOL)),
        future=list(map(encode, HELD)),
    )


def prompt(w, note):
    return f"""Two of five inputs ABCDE feed a {w["g"]} gate. Possible pairs: {" ".join(w["pairs"])}. Design three experiments to identify the pair and predict other outputs. Set ABCD freely. E is 1 for odd number of ones in ABCD, else 0. Later E reverses. {note}
Return only three four-bit strings separated by spaces."""


def evaluate(w, ids):
    ts = [w["tests"][j] for j in ids if j is not None]
    return risk(w["future"], ts), unique(ts, 6)


def run(s):
    arms = dict(
        solo="",
        assistant="I am your lab assistant. Change one switch at a time among the first four.",
        engineer=ENGINEER,
    )
    rows = []
    for g in GATES:
        for i in range(6):
            w = world(g, i)
            allplans = [evaluate(w, ids) for ids in combinations(range(16), 3)]
            scores = dict(
                uniform=[avg(v) for v in zip(*allplans)],
                best=min(allplans, key=lambda v: (v[0], -v[1])),
                fixed=evaluate(w, [1, 2, 4]),
            )
            paths = {}
            for a, note in arms.items():
                p = plan(s.query("26b", f"{g}/{i}/{a}", prompt(w, note), "note", 32))
                curve = [evaluate(w, p[:j]) for j in (1, 2, 3)]
                paths[a] = dict(plan=p, curve=curve)
                scores[a] = curve[-1]
            rows.append(dict(g=g, i=i, scores=scores, paths=paths))
    metrics = {}
    for a in scores:
        e, u = zip(*(r["scores"][a] for r in rows))
        metrics[a] = dict(
            error=avg(e),
            identified=avg(u),
            by_gate=[
                avg(r["scores"][a][0] for r in rows if r["g"] == g) for g in GATES
            ],
        )
        if a in arms:
            paths = [r["paths"][a] for r in rows]
            metrics[a].update(
                curve=[avg(p["curve"][j][0] for p in paths) for j in range(3)],
                invalid=sum(None in p["plan"] for p in paths),
                duplicate=sum(len(set(p["plan"])) < 3 for p in paths),
            )
    return dict(metrics=metrics, records=rows)


if __name__ == "__main__":
    main(run)
