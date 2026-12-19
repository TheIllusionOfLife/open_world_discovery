"""Matched two-call translation and revision with independently shuffled peer labs."""

from random import Random
from statistics import mean
from frontier_learn import problem, display, score, propose, report
from frontier_transfer import history
from relay import main
from relay_content import contrast

BLOCKS = range(400, 408)


def packet(b, a):
    t, r = problem(b)
    return display(
        r if a == "C0" else history(b, t, [0, 1, 2], "peer"), a in ("C1", "C3")
    )


def effects(v):
    a, b, c, d = [v[f"C{i}"] for i in range(1, 5)]
    return dict(
        history=(b - a + d - c) / 2,
        size=(c - a + d - b) / 2,
        interaction=(d - c) - (b - a),
    )


def run(s):
    peers = {b: {} for b in BLOCKS}
    for a in ("C3", "C4", "C0", "C1", "C2"):
        for b in BLOCKS:
            role = (
                "Review your own data."
                if a == "C0"
                else "Another lab requests a translation. Use your past observations if available."
            )
            peers[b][a] = propose(
                s,
                "e4b" if a in ("C3", "C4") else "26b",
                f"{b}/{a}/sender",
                b,
                packet(b, a),
                role,
            )
    methods = {}
    for b in BLOCKS:
        messages = peers[b] | {"C5": peers[b - 1 if b > 400 else 407]["C4"]}
        order = list(messages)
        Random(b).shuffle(order)
        methods[b] = {
            a: propose(
                s,
                "26b",
                f"{b}/{a}/revise",
                b,
                packet(b, "C0"),
                "Candidate position codes " + messages[a],
            )
            for a in order
        }
    rows = [score(b, problem(b)[0], methods[b]) | dict(sender=peers[b]) for b in BLOCKS]
    es = [effects(r["scores"]) for r in rows]
    return dict(
        summary=report(rows, "C0"),
        effects={k: contrast([e[k] for e in es], [0] * len(es)) for k in es[0]},
        sender_hit={
            a: mean(float(r["truth"] == r["sender"][a]) for r in rows)
            for a in peers[400]
        },
        rows=rows,
    )


if __name__ == "__main__":
    main(run)
