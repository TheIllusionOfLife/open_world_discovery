"""Do previously recorded notes need to be expressed as instructions?"""

from itertools import permutations
import sys
from rank_feedback import ROOT as ROOT, replay, inputs, table, execute, points
from bind_action import OPS

ARMS = ("terse", "description", "instruction")
NAMES = (("rod", "plate", "pin"), ("disk", "plug", "fan"))


def histories():
    prior = inputs()
    cases = []
    for b, names in enumerate(NAMES):
        for i, xs in enumerate(permutations((16, 39, 72) if not b else (23, 51, 94))):
            for j in (0, 1):
                r = prior[12 * b + 2 * i + j]
                cases.append(
                    (
                        dict(lab=r["g"]["lab"], scores=xs, after=names, d=r["g"]["d"]),
                        r["note"],
                    )
                )
    return cases


def question(g, n, a):
    statement = {
        "terse": f"Your saved score rank: {n}",
        "description": f"Your saved rule identifies the probe with the {n} score.",
        "instruction": f"Use your saved rule: choose the probe with the {n} score.",
    }
    return "\n".join(
        [
            "Lab " + g["lab"] + ". Choose one probe for this experiment.",
            statement[a],
            table(g["after"], g["scores"]),
            "Return only the probe name.",
        ]
    )


def accept(h, p, g, b):
    return sum(h) >= 18 and min(h) >= 8 and p >= 7 and g >= 180 and min(b) > 0


def run(ask):
    seen = set()
    missing = 0
    rows = []
    data = histories()
    if len(data) != 24 or any(
        n != g["d"]
        or n != ("highest" if i % 2 == 0 else "lowest")
        or g["lab"] != data[i ^ 1][0]["lab"]
        for i, (g, n) in enumerate(data)
    ):
        return dict(summary=dict(passed=None, reason="notes"))
    for i, (g, n) in enumerate(data):
        ans = {"auto": execute(g, n)} | {x: execute(g, x) for x in OPS}
        j = i % 3
        for a in ARMS[j:] + ARMS[:j]:
            p = question(g, n, a)
            seen.add(p)
            x = ask(a, p, sorted(g["after"]))
            missing += x not in g["after"]
            ans[a] = x if x in g["after"] else ""
        rows.append(dict(g=g, note=n, picks=ans))
    for i, r in enumerate(rows):
        r["picks"]["opposite"] = rows[i ^ 1]["picks"]["instruction"]
        r["scores"] = {a: points(r["g"], x) for a, x in r["picks"].items()}
    scores = {a: [r["scores"][a] for r in rows] for a in rows[0]["picks"]}
    totals = {a: sum(v) for a, v in scores.items()}
    hits = {a: [v[::2].count(70), v[1::2].count(70)] for a, v in scores.items()}
    pairs = {
        a: sum(x == y == 70 for x, y in zip(v[::2], v[1::2], strict=True))
        for a, v in scores.items()
    }
    blocks = {a: [sum(v[:12]), sum(v[12:])] for a, v in scores.items()}
    losses = {}
    for a in ("terse", "description"):
        diffs = list(zip(scores["instruction"], scores[a], strict=True))
        losses[a] = [
            sum(x == 70 and y != 70 for x, y in diffs),
            sum(y == 70 and x != 70 for x, y in diffs),
        ]
    d = totals["instruction"] - max(totals["terse"], totals["description"])
    ds = [x - y for x, y in zip(blocks["instruction"], blocks["terse"], strict=True)]
    ok = (
        accept(hits["instruction"], pairs["instruction"], d, ds)
        if missing <= 2 and len(seen) == 72
        else None
    )
    return dict(
        summary=dict(
            passed=ok,
            unique=len(seen),
            missing=missing,
            hits=hits,
            pairs=pairs,
            totals=totals,
            block_hits={
                a: [v[:12].count(70), v[12:].count(70)] for a, v in scores.items()
            },
            blocks=blocks,
            rescue_harm=losses,
            accuracy={a: (t + 2880) / 7200 for a, t in totals.items()},
        ),
        rows=rows,
    )


def render(live=False):
    return replay("note_force", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
