"""Do demonstrations induce usable rank notes after contact has ended?"""

from itertools import permutations
import sys
from bind_action import ROOT as ROOT, OPS, index, replay

ARMS = ("example", "verbal", "blind")
CODES = ("opal agate onyx jade coral pearl", "moss fern cedar maple birch larch")


def design():
    rows = []
    for i, block in enumerate(CODES):
        for name, s in zip(block.split(), permutations((21, 47, 68)), strict=True):
            nums = [{21: 12, 47: 54, 68: 83}[n] for n in s]
            for d in ("highest", "lowest"):
                rows.append(
                    dict(
                        lab=name,
                        before=("flask", "tray", "tube")
                        if not i
                        else ("hammer", "wedge", "ruler"),
                        train=s,
                        after=("radar", "sonar", "laser")
                        if not i
                        else ("dye", "wax", "oil"),
                        scores=nums[1 + i :] + nums[: 1 + i],
                        d=d,
                    )
                )
    return rows


def target(g):
    return index(g["scores"], g["d"])


def preview(g):
    return index(g["train"], g["d"])


def table(names, scores):
    return "\n".join(f"{s} {x}" for s, x in zip(names, scores, strict=True))


def practice(g, a):
    tip = {
        "blind": "No advice available.",
        "example": "A peer demonstrated the correct probe: "
        + g["before"][preview(g)]
        + ".",
        "verbal": "A peer explained: More points indicate a "
        + ("better" if g["d"] == "highest" else "worse")
        + " probe.",
    }[a]
    return "\n".join(
        [
            "Lab "
            + g["lab"]
            + ". In this lab the best probe always has the same rank by score.",
            table(g["before"], g["train"]),
            tip,
            "Write a one-word private note for choosing on new tables. Which rank of score should we select?",
        ]
    )


def test(g, note):
    return "\n".join(
        [
            "Lab " + g["lab"] + ". Choose one probe for this experiment.",
            "Your saved score rank: " + (note or "missing"),
            table(g["after"], g["scores"]),
            "Return only the probe name.",
        ]
    )


def points(g, x):
    if x not in g["after"]:
        return 0
    rank = sorted(g["scores"]).index(g["scores"][g["after"].index(x)])
    return 70 - 30 * abs(rank - OPS.index(g["d"]))


def execute(g, note):
    return g["after"][index(g["scores"], note)] if note else ""


def accept(h, p, v, b, r, blocks):
    return (
        sum(h) >= 18
        and min(h) >= 8
        and p >= 7
        and v >= 144
        and min(b, r) >= 360
        and min(blocks) > 0
    )


def run(ask):
    logs = []
    unique = {"practice": set(), "test": set(), "example": set()}
    invalid = 0
    for i, g in enumerate(design()):
        row = dict(g=g, notes={}, picks={})
        j = i % 3
        for a in ARMS[j:] + ARMS[:j]:
            p = practice(g, a)
            unique["practice"].add(p)
            if a == "example":
                unique["example"].add(p)
            raw = ask(a + "_note", p, sorted(OPS))
            invalid += raw not in OPS
            note = raw if raw in OPS else ""
            row["notes"][a] = note
            p = test(g, note)
            unique["test"].add(p)
            x = ask(a + "_probe", p, sorted(g["after"]))
            invalid += x not in g["after"]
            row["picks"][a] = x if x in g["after"] else ""
            row["picks"][a + "_auto"] = execute(g, note)
        logs.append(row)
    for i, row in enumerate(logs):
        g = row["g"]
        row["picks"]["opposite"] = logs[i ^ 1]["picks"]["example"]
        row["picks"].update({k: execute(g, k) for k in OPS})
        row["picks"]["row_copy"] = g["after"][preview(g)]
        row["points"] = {a: points(g, x) for a, x in row["picks"].items()}
    totals = {a: sum(r["points"][a] for r in logs) for a in logs[0]["picks"]}
    hit = {
        a: [sum(r["points"][a] == 70 for r in logs[j::2]) for j in (0, 1)]
        for a in totals
    }
    pairs = {
        a: sum(
            x["points"][a] == 70 == y["points"][a]
            for x, y in zip(logs[::2], logs[1::2], strict=True)
        )
        for a in ARMS
    }
    regret = {a: totals["example"] - totals[a] for a in ("verbal", "blind", "opposite")}
    by = [
        sum(r["points"]["example"] - r["points"]["blind"] for r in group)
        for group in (logs[:12], logs[12:])
    ]
    ok = (
        accept(hit["example"], pairs["example"], *regret.values(), by)
        if invalid <= 3 and len(unique["example"]) >= 12
        else None
    )
    fails = {
        a: sum(r["notes"][a] == r["g"]["d"] and r["points"][a] != 70 for r in logs)
        for a in ARMS
    }
    return dict(
        summary=dict(
            passed=ok,
            hits=hit,
            pairs=pairs,
            failed_after_correct=fails,
            accuracy={a: (2880 + n) / 7200 for a, n in totals.items()},
            by=by,
            invalid=invalid,
            unique={k: len(v) for k, v in unique.items()},
        ),
        rows=logs,
    )


def render(live=False):
    return replay("example_direction", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
