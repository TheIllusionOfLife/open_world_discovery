"""Observe a transition from progress to a high-error plateau. Offline by default."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random

import revision_scope as r
from revision_retry import charge, combine

LOG = Path(__file__).parent / "evidence/late_plateau.jsonl"
LAWS = (
    ("b*abs(a-c)+a", "c*abs(a+b)-b"),
    ("c*max(a,b)+a", "b*min(a,c)-c"),
    ("a*b-c+abs(a+c)", "b*c+a-abs(a-b)"),
    ("b*min(a+c,b)", "c*max(b-a,c)"),
)
DEV = ("0", "0")


def panels(j, *, development=False):
    seed = f"463/late/dev/{j}" if development else f"463/late/{j}"
    triples = Random(seed).sample(list(product(range(-3, 4), repeat=3)), 244)
    rows = []
    for i, (a, b, c) in enumerate(triples):
        d = i % 2
        labels = (
            (0, 0)
            if development
            else (
                (b * abs(a - c) + a, c * abs(a + b) - b),
                (c * max(a, b) + a, b * min(a, c) - c),
                (a * b - c + abs(a + c), b * c + a - abs(a - b)),
                (b * min(a + c, b), c * max(b - a, c)),
            )[j]
        )
        rows.append(((a, b, c, d), labels[d]))
    return rows[:20], rows[20:84], rows[84:]


def exclusion(best, novel):
    """All early stops follow from monotone retained loss or edits remaining."""
    k = len(best)
    if best[-1] < 64:
        return "floor"
    if k <= 2 and best[-1] < 80:
        return "early_room"
    if k == 5 and best[1] - best[4] < 16:
        return "little_progress"
    if k > 5 and best[4] - best[-1] >= 8:
        return "late_progress"
    if k >= 7 and novel + (8 - k) < 2:
        return "repetition"
    return None


def decision(reasons):
    lower = reasons.count("candidate")
    upper = lower + reasons.count("interrupted")
    outcome = "positive" if lower >= 2 else "negative" if upper < 2 else "inconclusive"
    return dict(lower=lower, upper=upper, outcome=outcome)


def predictions(pair, feedback):
    return tuple(r.f.evaluate(pair[x[3]], x) for x, _ in feedback)


def search(ask, j, shown, feedback, windows):
    pair = ["0", "0"]
    scores = r.loss(pair, feedback)
    steps = []
    best = []
    seen = set()
    novel = 0
    reason = None
    for k in range(1, 9):
        arm = "start" if k == 1 else "partial"
        q = r.make_request(j, arm, k, shown, steps, pair, scores)
        q["body"]["options"]["seed"] = 3416000 + 100 * j + k
        window = "opening" if k <= 2 else "early" if k <= 5 else "late"
        z = charge(ask, q, windows[window])
        proposal, status = r.decode(z, q, pair)
        step, pair, scores = r.retain(arm, proposal, status, feedback, pair, scores)
        steps.append(step)
        if proposal is None:
            reason = "interrupted"
            break
        # Count distinct attempted predictions, including rejected alternatives.
        vector = predictions(proposal, feedback)
        if k > 5:
            step["novel"] = vector not in seen
            novel += step["novel"]
        seen.add(vector)
        best.append(step["retained"])
        reason = exclusion(best, novel)
        if reason is not None:
            break
    early_gain = best[1] - best[4] if len(best) >= 5 else None
    return dict(
        j=j,
        reason=reason,
        valid=len(best),
        best=best,
        novel=novel,
        early_gain=early_gain,
        early=early_gain is not None and early_gain >= 16 and best[4] >= 64,
        late_gain=best[4] - best[7] if len(best) == 8 else None,
        changed=sum(any(s.get("changed", ())) for s in steps[1:]),
        accepted=sum(s["accepted"] for s in steps[1:]),
        selected=pair,
        feedback=scores,
        steps=steps,
    )


def study(ask, *, development=False):
    costs = {
        name: Counter(calls=0, inputs=0, tokens=0, seconds=0, missing_usage=0)
        for name in ("opening", "early", "late")
    }
    systems = []
    panels_by_system = []
    for j in range(4):
        shown, feedback, held = panels(j, development=development)
        systems.append(search(ask, j, shown, feedback, costs))
        panels_by_system.append((shown, feedback, held))

    # All paths are fixed before any held scores or witness comparisons.
    for path, (shown, feedback, held) in zip(systems, panels_by_system, strict=True):
        witness = DEV if development else LAWS[path["j"]]
        if sum(r.loss(witness, shown + feedback + held)):
            raise ValueError("unattainable witness")
        path["held"] = r.loss(path["selected"], held)
        if path["reason"] is None:
            path["reason"] = "candidate" if sum(path["held"]) >= 160 else "held_floor"

    reasons = [p["reason"] for p in systems]
    return dict(
        **decision(reasons),
        reasons=reasons,
        early_count=sum(p["early"] for p in systems),
        omit=[decision(reasons[:j] + reasons[j + 1 :]) for j in range(4)],
        cost=combine(*costs.values()),
        windows={k: combine(v) for k, v in costs.items()},
        systems=systems,
    )


def replay(path=LOG, *, live=False, development=False):
    if live:
        path.parent.mkdir(parents=True, exist_ok=True)
    log = r.f.Recorder(path, live)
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
