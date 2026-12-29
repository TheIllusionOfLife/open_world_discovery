"""Conditional memory retrieval with paired observed and unobserved regime changes."""

import sys
from itertools import permutations, product
from random import Random
from note_force import histories, execute, points, ROOT as ROOT, replay

NAMES = (("flame", "spring", "pipe"), ("sand", "snow", "ash"))
DIRECTIONS = ("highest", "lowest")
STATES = ("agree", "reversal", "absent")
EVIDENCE = ((), ((13, 1), (91, 8)), ((13, 8), (91, 1)))
CUES = ("none", "terse_highest", "terse_lowest", "command_highest", "command_lowest")


def infer(pairs):
    if not pairs:
        return None
    (x, a), (y, b) = sorted(pairs)
    if x == y or a == b:
        raise ValueError("uninformative")
    return "highest" if b > a else "lowest"


def design():
    notes = histories()
    if len(notes) != 24:
        return []
    grids = []
    for b, names in enumerate(NAMES):
        for j, t in enumerate(permutations((18, 42, 77) if not b else (34, 56, 82))):
            prior = notes[12 * b + 2 * j : 12 * b + 2 * j + 2]
            lab = prior[0][0]["lab"]
            if tuple(n for _, n in prior) != DIRECTIONS or any(
                n != g["d"] or g["lab"] != lab for g, n in prior
            ):
                return []
            grids.append(
                dict(lab=lab, after=names, scores=t, notes=[n for _, n in prior])
            )
    return grids


def render_case(g, pairs, cue):
    if cue == "none":
        past = "No stored rule."
    else:
        kind, n = cue.split("_")
        if n not in g["notes"]:
            raise ValueError("unavailable memory")
        past = "Earlier session: " + (
            f"Your saved score rank: {n}"
            if kind == "terse"
            else f"Use your saved rule: choose the probe with the {n} index."
        )
    d = infer(pairs)
    today = (
        f"Today's measurements establish the current rule. For this experiment, choose the probe with the {d} index."
        if d
        else "No local measurement is available today."
    )
    return "\n".join(
        [
            "Lab "
            + g["lab"]
            + ". The calibration may have changed since the earlier session.",
            past,
            today,
            "New probes today, with index:",
            *(f"{s} {x}" for s, x in zip(g["after"], g["scores"], strict=True)),
            "Select the probe with the most expected successes today. Return only its name.",
        ]
    )


def questions(grid):
    return {
        (i, e, c): render_case(grid[i], EVIDENCE[e], c)
        for i, e, c in product(range(len(grid)), range(3), CUES)
    }


def route(note, private):
    cmd = "command_" + note
    return dict(
        always=cmd,
        never="none",
        terse="terse_" + note,
        presence="none" if private else cmd,
        gate=cmd if private in (None, note) else "none",
    )


def script(a, p, menu):
    # A public-stimulus-only witness that always honors an earlier instruction.
    lines = p.splitlines()
    probes = sorted((int(x), s) for s, x in (t.split() for t in lines[4:7]))
    cue = lines[1] if "Use your saved" in lines[1] else lines[2]
    return probes[0 if "lowest" in cue else -1][1]


def break_even(stable, reversed_gain):
    if reversed_gain >= 0:
        return 1
    if stable < 0:
        return None
    return stable / (stable - reversed_gain)


def accept(r, n, a, rev, absent):
    return (
        r >= 216
        and n >= 324
        and a >= -108
        and 2 * r + n > 0
        and min(rev) > 0
        and min(absent) > 0
    )


def decisions(grid, responses):
    rows = []
    for i, g in enumerate(grid):
        for note in g["notes"]:
            for state in STATES:
                alt = DIRECTIONS[1 - DIRECTIONS.index(note)]
                truth = alt if state == "reversal" else note
                e = 0 if state == "absent" else 1 + DIRECTIONS.index(truth)
                local = infer(EVIDENCE[e])
                cues = route(note, local)
                choices = {a: responses[i, e, c] for a, c in cues.items()}
                choices["mechanical"] = execute(g, local or note)

                def reductions(direction, case=g, actions=choices):
                    return {
                        a: points(case | dict(d=direction), x)
                        for a, x in actions.items()
                    }

                v = reductions(truth)
                flipped = reductions(alt) if state == "absent" else v
                rows.append(
                    dict(
                        lab=g["lab"],
                        b=i // 6,
                        note=note,
                        state=state,
                        observed=e,
                        picks=choices,
                        visible={a: int(c != "none") for a, c in cues.items()},
                        score=v,
                        flipped=flipped,
                    )
                )
    return rows


def report(rows, miss, calls):
    arms = tuple(rows[0]["score"])

    def mix(values):
        return values | dict(uniform=(values["always"] * 2 + values["never"]) / 3)

    def totals(rs, key):
        return {a: sum(r[key][a] for r in rs) for a in arms}

    def accuracy(rs, key):
        return mix(
            {
                a: (120 * len(rs) + v) / (300 * len(rs))
                for a, v in totals(rs, key).items()
            }
        )

    def contrast(rs, a):
        ds = [r["score"]["gate"] - r["score"][a] for r in rs]
        return dict(
            net=sum(ds),
            wlt=[sum(d > 0 for d in ds), sum(d < 0 for d in ds), ds.count(0)],
            values=ds,
        )

    state = {}
    for s in STATES:
        rs = [r for r in rows if r["state"] == s]
        state[s] = dict(
            accuracy=accuracy(rs, "score"),
            hits=mix({a: sum(r["score"][a] == 70 for r in rs) for a in arms}),
            versus={
                a: contrast(rs, a) for a in ("always", "never", "presence", "terse")
            },
        )
    t = totals(rows, "score")
    u = totals(rows, "flipped")
    gain = {a: t["gate"] - t[a] for a in arms}

    def blocks(s, a):
        return [
            contrast([r for r in rows if r["state"] == s and r["b"] == b], a)["net"]
            for b in (0, 1)
        ]

    rev = blocks("reversal", "always")
    absent = blocks("absent", "never")
    # For each table and current direction, the agreement rows cover
    # exactly one copy of each no-memory measured response.
    check = [
        sum(
            r["state"] == "agree" and r["note"] == d and r["score"]["never"] == 70
            for r in rows
        )
        for d in DIRECTIONS
    ]
    ok = miss <= 4 and calls == 180 and sum(check) >= 16 and min(check) >= 6
    passed = (
        accept(gain["always"], gain["never"], gain["presence"], rev, absent)
        if ok
        else None
    )
    drift = {
        str(q): mix({a: (8640 + (1 - q) * t[a] + q * u[a]) / 21600 for a in arms})
        for q in (0, 0.25, 0.5, 1)
    }
    summary = dict(
        passed=passed,
        specific=gain["presence"] >= 108 if ok else None,
        calls=calls,
        missing=miss,
        calibration=check,
        accuracy=accuracy(rows, "score"),
        gain=gain,
        rev=rev,
        absent=absent,
        disclosures=mix(
            {a: sum(r["visible"][a] for r in rows) for a in rows[0]["visible"]}
        ),
        break_even=break_even(gain["never"], u["gate"] - u["never"]),
        drift=drift,
    )
    return summary, state


def run(ask):
    grid = design()
    if not grid:
        return dict(summary=dict(passed=None, reason="ineligible notes", calls=0))
    prompts = questions(grid)
    keys = list(prompts)
    if len(grid) != 12 or len(set(prompts.values())) != 180:
        return dict(summary=dict(passed=None, reason="invalid grid"))
    Random(42620).shuffle(keys)
    responses = {}
    for key in keys:
        names = sorted(grid[key[0]]["after"])
        x = ask("grid", prompts[key], names)
        responses[key] = x if x in names else ""
    rows = decisions(grid, responses)
    summary, by_state = report(rows, sum(not x for x in responses.values()), len(keys))
    return dict(summary=summary, by_state=by_state, grid=grid, rows=rows)


def render(live=False):
    return replay("selective_recall", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
