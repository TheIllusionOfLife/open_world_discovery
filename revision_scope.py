"""Compare four partial versus whole revisions from one shared Muse proposal."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random
import re

import formula_stall as f

LOG = Path(__file__).parent / "evidence/revision_scope.jsonl"
ARMS = ("whole", "partial")
STATES = ("zero", "one")
LAWS = (
    ("a*b+abs(c-b)", "a*c-abs(b)"),
    ("max(a-b,c*b)", "min(a+c,b*c)"),
    ("abs(a+b)*c-b", "abs(c-a)*b+c"),
    ("a*max(b,c)-b", "c*min(a,b)+a"),
)
DEV = ("a*b-abs(c)", "abs(a-c)+b")
INTRO = """Fit a two-state device. For d=0 predict y with formula zero. For d=1 predict y with formula one. No noise. This is a short iterative search, not a proof. Make a quick guess now; the evaluator does the arithmetic. Lower mean absolute error (MAE) on other rows is better.
Each expression may use only a,b,c (integers from -3 to 3), digits 0 to 9 as single integers, +, -, *, parentheses, abs(x), min(x,y), max(x,y). Python syntax, max 55 characters per expression. No d, comparisons, powers, division or assignments.
a b c d y
"""
HINT = dict(
    start="First proposal. Submit both expressions in JSON keys zero and one.",
    whole="Reconsider the complete formula for both states. Submit both expressions in JSON keys zero and one. You can keep any good part.",
    partial="Choose one state to revise. Submit just its expression in JSON. Use keys zero and one. Leave the other string empty to retain that part of the incumbent.",
)
SCHEMA = {
    "type": "object",
    "properties": {key: {"type": "string"} for key in STATES},
    "required": list(STATES),
    "additionalProperties": False,
}


def panels(j, *, development=False):
    rng = Random(86001 + j if development else f"463/revision/{j}")
    xs = rng.sample(list(product(range(-3, 4), repeat=3)), 244)
    rows = []
    for n, (a, b, c) in enumerate(xs):
        d = n % 2
        values = (
            (a * b - abs(c), abs(a - c) + b)
            if development
            else (
                (a * b + abs(c - b), a * c - abs(b)),
                (max(a - b, c * b), min(a + c, b * c)),
                (abs(a + b) * c - b, abs(c - a) * b + c),
                (a * max(b, c) - b, c * min(a, b) + a),
            )[j]
        )
        rows.append(((a, b, c, d), values[d]))
    return rows[:20], rows[20:84], rows[84:]


def loss(pair, panel):
    sums = [0, 0]
    for x, y in panel:
        d = x[3]
        sums[d] += abs(f.evaluate(pair[d], x) - y)
    return sums


def describe(pair, sums):
    return f"zero={pair[0]} one={pair[1]} MAE zero={sums[0] / 32} one={sums[1] / 32}"


def make_request(j, arm, k, shown, history, incumbent, scores):
    table = "\n".join(" ".join(map(str, (*x, y))) for x, y in shown)
    lines = []
    for i, step in enumerate(history, 1):
        desc = (
            describe(step["proposal"], step["feedback"])
            if step["status"] == "ok"
            else "no valid proposal (" + step["status"] + ")"
        )
        lines.append(f"Turn {i}: {desc}")
    if history:
        lines.append("Incumbent " + describe(incumbent, scores) + ".")
    prompt = INTRO + table + "\n" + "\n".join([*lines, HINT[arm]])
    q = f.b.request(f"{j}/{arm}/{k}", prompt, None)
    q["body"]["format"] = SCHEMA
    q["body"]["options"]["seed"] = 3317000 + 100 * j + k
    return q


def unique_keys(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate response field")
    return dict(items)


def decode(row, req, incumbent):
    why = f.completion_failure(row, req)
    if why is not None:
        return None, why
    try:
        obj = json.loads(row["raw"], object_pairs_hook=unique_keys)
    except (ValueError, RecursionError, TypeError):
        return None, "format"
    return apply_edit(obj, req["arm"], incumbent)


def apply_edit(obj, arm, incumbent):
    if (
        type(obj) is not dict
        or set(obj) != set(STATES)
        or not all(type(s) is str for s in obj.values())
    ):
        return None, "format"
    if sum(s != "" for s in obj.values()) != (1 if arm == "partial" else 2):
        return None, "scope"
    pair = list(incumbent)
    for i, name in enumerate(STATES):
        s = obj[name]
        if s == "":
            continue
        if (
            len(s) > 55
            or not re.fullmatch(r"[abc0-9 ()+*,\-simnx]+", s)
            or re.search(r"\b0[box]", s)
        ):
            return None, "formula"
        try:
            f.evaluate(s, (0, 0, 0, 0))
        except (ValueError, RecursionError):
            return None, "formula"
        pair[i] = s.strip()
    return pair, "ok"


def passes(partial, whole, held_difference):
    return partial >= 3 and partial > whole and held_difference <= 80


def candidate(complete, second, last, held):
    return complete and last >= 64 and second - last < 8 and held >= 160


def attempt(ask, j, arm, k, shown, feedback, history, pair, scores, cost):
    q = make_request(j, arm, k, shown, history, pair, scores)
    z = ask(q)
    proposed, status = decode(z, q, pair)
    cost.update(
        calls=1,
        inputs=z.get("inputs") or 0,
        tokens=z.get("tokens") or 0,
        seconds=z["elapsed"],
        missing_usage=int(not z.get("inputs") or not z.get("tokens")),
    )
    return retain(arm, proposed, status, feedback, pair, scores)


def retain(arm, proposed, status, feedback, pair, scores):
    """Compare intact pairs, retaining the incumbent on failures and ties."""
    step = dict(status=status, accepted=False)
    if proposed is not None:
        losses = loss(proposed, feedback)
        changed = [a != b for a, b in zip(proposed, pair, strict=True)]
        accepted = arm == "start" or sum(losses) < sum(scores)
        step.update(
            proposal=proposed, feedback=losses, changed=changed, accepted=accepted
        )
        if accepted:
            pair, scores = proposed, losses
    step["retained"] = sum(scores)
    return step, pair, scores


def search(ask, j, shown, feedback, costs):
    fallback = ["0", "0"]
    first, pair, scores = attempt(
        ask,
        j,
        "start",
        1,
        shown,
        feedback,
        [],
        fallback,
        loss(fallback, feedback),
        costs["start"],
    )
    task = dict(j=j, start=first, initial=pair, initial_feedback=scores)
    for mode in ARMS:
        task[mode] = dict(steps=[], selected=pair, feedback=scores)
    for k in range(2, 6):
        for mode in ARMS if (j + k) % 2 == 0 else ARMS[::-1]:
            arm = task[mode]
            step, arm["selected"], arm["feedback"] = attempt(
                ask,
                j,
                mode,
                k,
                shown,
                feedback,
                [first, *arm["steps"]],
                arm["selected"],
                arm["feedback"],
                costs[mode],
            )
            arm["steps"].append(step)
    return task


def validate(task, held, witness, *, modes=ARMS):
    if sum(loss(witness, held)):
        raise ValueError("witness drift")
    task["initial_held"] = loss(task["initial"], held)
    for mode in modes:
        arm = task[mode]
        steps = arm["steps"]
        arm["held"] = loss(arm["selected"], held)
        arm["valid"] = sum(step["status"] == "ok" for step in steps)
        arm["complete"] = arm["valid"] == 4
        arm["all_five"] = arm["complete"] and task["start"]["status"] == "ok"
        arm["candidate"] = candidate(
            arm["all_five"],
            steps[0]["retained"],
            steps[-1]["retained"],
            sum(arm["held"]),
        )


def tally(tasks, mode, cost):
    rows = [z[mode] for z in tasks]
    steps = [s for row in rows for s in row["steps"]]
    valid = [s for s in steps if s["status"] == "ok"]
    return dict(
        complete=sum(t["complete"] for t in rows),
        all_five=sum(t["all_five"] for t in rows),
        valid=len(valid),
        statuses=Counter(t["status"] for t in steps),
        changed_by_state=[sum(s["changed"][i] for s in valid) for i in (0, 1)],
        noop=sum(not any(t["changed"]) for t in valid),
        accepted=sum(t["accepted"] for t in valid),
        joint_accepted=sum(t["accepted"] and all(t["changed"]) for t in valid),
        feedback=sum(sum(t["feedback"]) for t in rows),
        held=sum(sum(t["held"]) for t in rows),
        candidates=[z["j"] for z in tasks if z[mode]["candidate"]],
        cost=cost,
    )


def study(ask, *, development=False):
    costs = {name: Counter() for name in ("start", *ARMS)}
    tasks = []
    reserved = []
    for j in range(4):
        shown, feedback, held = panels(j, development=development)
        tasks.append(search(ask, j, shown, feedback, costs))
        reserved.append(held)
    # Finalize every action before opening any held panel.
    for j, t in enumerate(tasks):
        validate(t, reserved[j], DEV if development else LAWS[j])
    overall = sum(costs.values(), Counter())
    arms = {arm: tally(tasks, arm, costs["start"] + costs[arm]) for arm in ARMS}
    for cost in [overall, *costs.values(), *(a["cost"] for a in arms.values())]:
        cost["seconds"] = round(cost["seconds"], 4)
        cost.setdefault("missing_usage", 0)
    p, w = arms["partial"], arms["whole"]
    diff = p["complete"] - w["complete"]
    delta = p["held"] - w["held"]
    omit = [
        dict(
            completion=diff - t["partial"]["complete"] + t["whole"]["complete"],
            held=delta - sum(t["partial"]["held"]) + sum(t["whole"]["held"]),
        )
        for t in tasks
    ]
    return dict(
        outcome="positive"
        if passes(p["complete"], w["complete"], delta)
        else "negative",
        completion_difference=diff,
        held_difference=delta,
        omit=omit,
        arms=arms,
        cost=overall,
        physical_costs=costs,
        tasks=tasks,
    )


def replay(path=LOG, *, live=False, development=False):
    if live:
        path.parent.mkdir(parents=True, exist_ok=True)
    log = f.Recorder(path, live)
    result = study(log, development=development)
    if log.i != len(log.rows):
        raise ValueError("extra responses")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, default=LOG)
    parser.add_argument(
        "--live",
        action="store_true",
        help="collect missing requests on the shared local server",
    )
    args = parser.parse_args()
    print(json.dumps(replay(args.log, live=args.live), indent=2))
