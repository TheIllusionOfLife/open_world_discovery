from muse_session import main
from collections import Counter
from hashlib import sha256
import json
from lever_decision import result, RULES, IDS, log, means, read
from lever_twins import SETS
from lever_stories import story as story, ask, call, properties
from lever_branch import ROOT
from muse_session import VERSION, MODELS

HELD = [s for s in SETS if s != IDS]
NEW = [
    (
        "Maintenance lead",
        "I paired each configuration with its exact opposite. Each pair produced identical reports.",
        "I paired each configuration with its exact opposite. Each pair produced opposite reports.",
    ),
    (
        "Panel builder",
        "I could remove one connection and replace it by a constant without anyone noticing in any test.",
        "I could not replace even a single connection by a constant without breaking some test.",
    ),
    (
        "Auditor",
        "At every corner of the input cube, some adjacent corner produced a different result.",
        "At least one corner of the input cube gave the same result as all its adjacent corners.",
    ),
    (
        "Tutor",
        "I can pick a control that stays influential regardless of how the remaining ones are parked.",
        "For each control, I found a way to park the rest that made that control irrelevant.",
    ),
    (
        "Bench technician",
        "I found a group of exactly two buttons I could always press together to invert their settings without affecting the light.",
        "For each group of exactly two buttons, inverting their settings together changed the light in some trial.",
    ),
    (
        "Shift supervisor",
        "From all eight configurations I tried each single change. Out of 24 attempts, 16 changed the result.",
        "From all eight configurations I tried each single change. Out of 24 attempts, 12 changed the result.",
    ),
]


def note(i, k):
    row = NEW[i]
    return row[0] + ": " + row[1 if k == "E" else 2]


def usage():
    out = {}
    for k in [
        "execute",
        "single",
        "advice",
        "factor",
        "compiler",
        "stories",
        "revision",
        "adviser",
    ]:
        rows = list(
            map(json.loads, (ROOT / f"lever_{k}.jsonl").read_text().splitlines())
        )
        if (
            len({r["key"] for r in rows}) != len(rows)
            or len(rows) != json.loads((ROOT / f"lever_{k}.json").read_text())["calls"]
        ):
            raise ValueError(k)
        for r in rows:
            if (
                (r["body"]["model"], r["digest"]) != MODELS["gemma"][:2]
                or r["runtime"] != VERSION
                or r["body"]["options"]["temperature"] != 0
            ):
                raise ValueError(k)
        out[k] = len(rows)
    return out


def partition():
    counter = Counter()
    for ids in HELD:
        for k in RULES:
            matches = [v for v in RULES if log(v, ids) == log(k, ids)]
            group = (
                "unique"
                if len(matches) == 1
                else ("same" if len({v[0] for v in matches}) == 1 else "different")
            )
            counter[group] += 1
    return counter


def accept(g):
    x, y, a, b = g
    return x >= 0.01 and y >= 0.01 and min(a, b) > 0


def evaluate(signals, selected):
    conditions = {
        "none": (None, 0.5),
        "chosen": (0, selected),
        "replay": (1, selected),
        "moderate": (0, 0.8),
        "trust": (0, 1),
        "wrong": (1, 1),
        "informed": (2, 1),
    }
    rows = []
    for ids in HELD:
        for k in RULES:
            for role in range(6):
                for flip in range(2):

                    def score(mode, p):
                        if mode is None:
                            sig = None
                        elif mode == 2:
                            sig = k[0]
                        else:
                            kind = k[0] if mode == 0 else ("Q" if k[0] == "E" else "E")
                            sig = signals[role][kind][flip]
                        return result("lever-held", ids, k, sig, p)

                    rows.append(
                        (ids, k[0], role, {a: score(*v) for a, v in conditions.items()})
                    )

    def group(xs):
        return {a: means([r[3][a] for r in xs]) for a in conditions}

    summary = group(rows)
    by_kind = {k: group([r for r in rows if r[1] == k]) for k in "EQ"}
    gaps = [
        round(z[a]["loss"] - z["chosen"]["loss"], 7)
        for z, a in [
            (summary, "none"),
            (summary, "replay"),
            (by_kind["E"], "none"),
            (by_kind["Q"], "none"),
        ]
    ]
    return dict(
        metrics=summary,
        partition=partition(),
        gaps=gaps,
        accepted=accept(gaps),
        domains=by_kind,
        by_role=[group([r for r in rows if r[2] == i]) for i in range(6)],
        by_mask=[
            dict(ids=ids, values=group([r for r in rows if r[0] == ids]))
            for ids in HELD
        ],
    )


def run(s):
    if (
        sha256((ROOT / "lever_decision.json").read_bytes()).hexdigest()
        != "b88e7a92dbe3489569054ee845b422b775a713cab1410f0a4dd6d76fb3216148"
    ):
        raise ValueError("selection")
    if any(properties(t) != [k[0] == "Q"] * 6 for k, t in RULES.items()):
        raise ValueError("property")
    signals = [
        {
            k: [call(s, f"held/{i}/{k}/{f}", ask(note(i, k), f)) for f in range(2)]
            for k in "EQ"
        }
        for i in range(6)
    ]
    selected = read("decision")["selected"]
    return dict(
        stable=sum(r[k] == [k, k] for r in signals for k in "EQ"),
        correct=sum(r[k].count(k) for r in signals for k in "EQ"),
        selected=selected,
        previous=usage(),
        signals=signals,
        **evaluate(signals, selected),
    )


if __name__ == "__main__":
    main(run)
