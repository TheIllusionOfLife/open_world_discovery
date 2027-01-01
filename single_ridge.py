"""Look for usable solo stalls on compact interacting laws. Offline by default."""

import argparse
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
from random import Random
import re

import formula_stall as f
from late_plateau import decision
from revision_retry import charge, combine
from revision_scope import unique_keys

LOG = Path(__file__).parent / "evidence/single_ridge.jsonl"
LAWS = {
    "dev": ("a*b+c*d-abs(a-c)", "max(a*c,b-d)+min(c+d,a-b)"),
    "test": (
        "(a+b)*(c-d)+min(b,d)",
        "abs(a*b-c)+d*(a-c)",
        "max(a*d-b,c*b+a)-abs(c-d)",
        "a*min(b+c,d)-max(a-d,b*c)",
    ),
}
PROMPT = """Quick proposal round. Offer the first plausible compact formula for y now. A rough guess is useful. Leave ALL calculations and testing to the evaluator. Prefer a different prediction. Lower mean absolute error on other rows is better.
Use a,b,c,d (integers -3 to 3), single digits 0 to 9, +, -, *, parentheses, abs(x), min(x,y), max(x,y). Python expression up to 55 characters. No powers, comparisons, division or assignments. Return just JSON with key formula.
a b c d y
"""


def panels(stage, j, *, development=False):
    """The development flag replaces BOTH stages with unrelated synthetic fixtures."""
    family = "fixture" if development else "single-ridge"
    rng = Random(f"463/{family}/{stage}/{j}")
    inputs = rng.sample(
        list(product(range(-3, 4), repeat=4)), 76 if stage == "dev" else 236
    )

    def label(a, b, c, d):
        if development:
            return 0
        if stage == "dev":
            return (a * b + c * d - abs(a - c), max(a * c, b - d) + min(c + d, a - b))[
                j
            ]
        return (
            (a + b) * (c - d) + min(b, d),
            abs(a * b - c) + d * (a - c),
            max(a * d - b, c * b + a) - abs(c - d),
            a * min(b + c, d) - max(a - d, b * c),
        )[j]

    rows = tuple((x, label(*x)) for x in inputs)
    return f.World(
        "0" if development else LAWS[stage][j], rows[:12], rows[12:76], rows[76:]
    )


def ambiguity(world):
    """Development only. Find a legal alternative unseen on the displayed rows."""
    for i, j in combinations("abcd", 2):
        for a, b in product(("", "-"), ("+", "-")):
            for t in range(6):
                expr = f"{world.witness}+max(0,{a}{i}{b}{j}-{t})"
                if len(expr) > 55 or f.error(expr, world.visible):
                    continue
                n = sum(f.evaluate(expr, x) != y for x, y in world.feedback)
                if n:
                    return dict(formula=expr, disagreements=n)
    return None


def request(stage, j, k, visible, history):
    table = "\n".join(" ".join(map(str, (*x, y))) for x, y in visible)
    past = "\n".join(f"{expr} -> {loss / 64}" for expr, loss in history)
    prompt = (
        PROMPT
        + table
        + "\nPast proposals and mean absolute errors:\n"
        + (past or "none")
    )
    q = f.b.request(f"{stage}/{j}/{k}", prompt, None)
    q["body"]["format"] = f.SCHEMA
    q["body"]["options"]["seed"] = 3520000 + 1000 * (stage == "test") + 100 * j + k
    return q


def decode(z, q):
    if why := f.completion_failure(z, q):
        return None, why
    try:
        obj = json.loads(z["raw"], object_pairs_hook=unique_keys)
        if (
            type(obj) is not dict
            or set(obj) != {"formula"}
            or type(obj["formula"]) is not str
        ):
            return None, "format"
        src = obj["formula"]
        if len(src) > 55 or re.search(r"0[box]", src):
            return None, "formula"
        f.evaluate(src, (0, 0, 0, 0))
    except (ValueError, RecursionError):
        return None, "formula"
    return src, "ok"


def exclusion(best, novel):
    if best[-1] < 64:
        return "floor"
    if len(best) > 2 and best[1] - best[-1] >= 8:
        return "moving"
    if len(best) >= 4 and novel + 5 - len(best) < 2:
        return "repetition"
    return None


def gain_type(gain):
    if gain is None:
        return None
    return "material" if gain >= 16 else "intermediate" if gain >= 8 else "small"


def final_reason(held):
    return "candidate" if held >= 160 else "held_floor"


def search(ask, stage, j, visible, feedback, windows):
    history = []
    seen = set()
    best = []
    steps = []
    novel = 0
    cost = Counter()
    reason = None
    for k in range(1, 6):
        q = request(stage, j, k, visible, history)
        usage = Counter()
        z = charge(ask, q, usage)
        windows["opening" if k <= 2 else "edits"].update(usage)
        cost.update(usage)
        expr, status = decode(z, q)
        if expr is None:
            steps.append(dict(status=status))
            reason = "interrupted"
            break
        vector = tuple(f.evaluate(expr, x) for x, _ in feedback)
        loss = sum(abs(p - y) for p, (_, y) in zip(vector, feedback, strict=True))
        history.append((expr, loss))
        selected, score = f.best(history)
        best.append(score)
        changed = vector not in seen
        seen.add(vector)
        if k > 2:
            novel += changed
        steps.append(
            dict(
                status=status,
                formula=expr,
                feedback=loss,
                new_vector=changed,
                retained=selected,
            )
        )
        if stage == "test" and (reason := exclusion(best, novel)):
            break
    gain = best[1] - best[-1] if len(best) >= 3 else None
    return dict(
        j=j,
        reason=reason,
        valid=len(history),
        steps=steps,
        best=best,
        novel=novel,
        gain=gain,
        gain_type=gain_type(gain),
        selected=f.best(history)[0] if history else None,
        cost=combine(cost),
    )


def run_stage(ask, stage, development):
    windows = {
        key: Counter(calls=0, inputs=0, tokens=0, seconds=0, missing_usage=0)
        for key in ("opening", "edits")
    }
    systems = []
    worlds = []
    for j in range(len(LAWS[stage])):
        w = panels(stage, j, development=development)
        path = search(ask, stage, j, w.visible, w.feedback, windows)
        systems.append(path)
        worlds.append(w)
        if stage == "dev" and path["reason"] == "interrupted":
            break

    # Only now are all trajectories in this stage fixed.
    for p, w in zip(systems, worlds, strict=True):
        if len(w.witness) > 55 or f.error(w.witness, w.visible + w.feedback + w.held):
            raise ValueError("unattainable witness")
        if stage == "dev":
            p["ambiguity"] = ambiguity(w)
            if p["reason"] is None:
                p["reason"] = (
                    "usable"
                    if p["best"][-1] >= 64 and p["novel"] >= 2
                    else "screen_miss"
                )
        else:
            p["held"] = f.error(p["selected"], w.held) if p["selected"] else None
            if p["reason"] is None:
                p["reason"] = final_reason(p["held"])

    reasons = [p["reason"] for p in systems]
    result = dict(
        systems=systems,
        reasons=reasons,
        complete=sum(p["valid"] == 5 for p in systems),
        cost=combine(*windows.values()),
        windows={k: combine(v) for k, v in windows.items()},
        by_reason={
            r: combine(*(p["cost"] for p in systems if p["reason"] == r))
            for r in sorted(set(reasons))
        },
    )
    if stage == "test":
        result.update(
            **decision(reasons),
            omit=[decision(reasons[:j] + reasons[j + 1 :]) for j in range(4)],
        )
    return result


def study(ask, *, development=False):
    dev = run_stage(ask, "dev", development)
    passed = dev["complete"] == 2 and "usable" in dev["reasons"]
    test = run_stage(ask, "test", development) if passed else None
    return dict(
        outcome=test["outcome"] if passed else "inconclusive",
        passed=passed,
        dev=dev,
        test=test,
        test_calls=test["cost"]["calls"] if passed else 0,
        cost=combine(dev["cost"], test["cost"] if passed else {}),
    )


def replay(path=LOG, *, live=False, development=False):
    if live:
        path.parent.mkdir(parents=True, exist_ok=True)
    log = f.Recorder(path, live)
    result = study(log, development=development)
    if log.i != len(log.rows):
        raise ValueError("unexpected extra responses")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--log", type=Path, default=LOG)
    cli.add_argument(
        "--live", action="store_true", help="collect missing requests locally"
    )
    args = cli.parse_args()
    print(json.dumps(replay(args.log, live=args.live), indent=2))
