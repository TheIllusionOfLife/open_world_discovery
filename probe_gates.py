from itertools import combinations
from random import Random
from probe_design import GRID, risk, bits, avg, ABC
from probe_goal import parse
from relay import main

GATES = ("AND", "OR", "XOR")


def forecasts(g, x):
    f = {"AND": int.__and__, "OR": int.__or__, "XOR": int.__xor__}[g]
    return tuple(f(a, b) for a, b in combinations(x, 2))


def menu(g, i):
    rng = Random(f"gate/{g}/{i}")
    cols = [forecasts(g, x) for x in GRID]
    ids = []
    for z in (3, 2 if g == "XOR" else 1, 0):
        ids.append(
            rng.choice([j for j, c in enumerate(cols) if min(sum(c), 6 - sum(c)) == z])
        )
    if i >= 3:
        ids[1:] = ids[1:][::-1]
    k = i % 3
    ids = ids[-k:] + ids[:-k]
    return dict(
        inputs=ids,
        tests=[cols[j] for j in ids],
        future=[c for j, c in enumerate(cols) if j not in ids],
    )


def prompt(g, w, a):
    lines = []
    for letter, j, c in zip(ABC, w["inputs"], w["tests"], strict=True):
        row = letter + " " + bits(GRID[j])
        if a == "bits":
            row += " forecasts " + bits(c)
        if a == "counts":
            row += f" votes 0:{6 - sum(c)} 1:{sum(c)}"
        lines.append(row)
    hint = (
        "I wire panels. Imagine each possible hidden pair. Seek disagreement among the six predictions."
        if a == "tech"
        else ""
    )
    return f"""Exactly two of four wires feed an {g} gate. All six pairs equally likely. Choose one input pattern to split possible pairs as evenly as possible by the observed output bit.
{chr(10).join(lines)}
{hint}
Reply with A, B or C only."""


def run(s):
    arms = ("raw", "tech", "bits", "counts")
    rows = []
    for g in GATES:
        for i in range(6):
            w = menu(g, i)
            v = [risk(w["future"], [c]) for c in w["tests"]]
            loss = dict(best=min(v), random=avg(v), first=v[0])
            picks = {}
            for a in arms:
                pick = parse(s.query("26b", f"{g}/{i}/{a}", prompt(g, w, a), "note", 8))
                picks[a] = pick
                loss[a] = v[ABC.index(pick or "A")]
            rows.append(dict(g=g, i=i, picks=picks, loss=loss))
    result = {}
    for a in loss:
        r = dict(
            mean=avg(t["loss"][a] for t in rows),
            by_gate=[avg(t["loss"][a] for t in rows if t["g"] == g) for g in GATES],
        )
        if a in arms:
            r.update(
                hit=sum(t["picks"][a] == ABC[t["i"] % 3] for t in rows),
                invalid=sum(not t["picks"][a] for t in rows),
            )
        result[a] = r
    return dict(metrics=result, records=rows)


if __name__ == "__main__":
    main(run)
