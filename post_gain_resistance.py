"""Check whether progress gives way to a stall surviving two solo probes."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random

import formula_stall as f
from revision_retry import charge, combine
import single_ridge as ridge

LOG = Path(__file__).parent / "evidence/post_gain_resistance.jsonl"
ARMS = ("continue", "restart")
LAWS = {
    "dev": ("abs(a*d-c)+min(a+b,c*d)",),
    "test": (
        "max(a*b,c-d)+d*abs(a-c)",
        "min(a*d+b,b*c-d)-a*c",
        "(a-c)*max(b,d)+abs(a*d-b)",
        "b*min(c-d,a)+abs(a*c+d)",
    ),
}


def panels(stage, j, *, fixture=False):
    seed = "probe-fixture" if fixture else "post-gain"
    xs = Random(f"463/{seed}/{stage}/{j}").sample(
        list(product(range(-3, 4), repeat=4)), 236
    )

    def target(a, b, c, d):
        if fixture:
            return 0
        if stage == "dev":
            return abs(a * d - c) + min(a + b, c * d)
        return (
            max(a * b, c - d) + d * abs(a - c),
            min(a * d + b, b * c - d) - a * c,
            (a - c) * max(b, d) + abs(a * d - b),
            b * min(c - d, a) + abs(a * c + d),
        )[j]

    rows = tuple((x, target(*x)) for x in xs)
    return f.World(
        "0" if fixture else LAWS[stage][j], rows[:12], rows[12:76], rows[76:]
    )


def exclusion(best, novel):
    k = len(best)
    if best[0] < 80:
        return "early_floor"
    if best[-1] < 64:
        return "floor"
    if k >= 5 and best[0] - best[4] < 16:
        return "little_progress"
    if k > 5 and best[4] - best[-1] >= 8:
        return "moving"
    if k >= 7 and novel + 8 - k < 2:
        return "repetition"
    return None


def band(gain, threshold):
    if gain < 0:
        return "worse"
    if gain < threshold:
        return "small"
    return "intermediate" if gain < 2 * threshold else "material"


def probe_reason(feedback, held, feedback_gain, held_gain, novel, valid):
    # Only the best feedback loss is monotone, so partial held gains are descriptive.
    if feedback < 64:
        return "floor"
    if feedback_gain >= 8:
        return "feedback_gain"
    if valid < 3:
        return "interrupted"
    if held < 160:
        return "held_floor"
    if held_gain >= 20:
        return "held_gain"
    if not novel:
        return "repetition"
    return "resists"


def joint(h8, reasons):
    if h8 < 160:
        return "held_floor"
    if any(r not in ("interrupted", "resists") for r in reasons):
        return "excluded"
    if len(reasons) != 2 or "interrupted" in reasons:
        return "interrupted"
    return "resists"


def history(path):
    return [(s["formula"], s["feedback"]) for s in path["steps"] if s["status"] == "ok"]


def vector(expr, rows):
    return tuple(f.evaluate(expr, x) for x, _ in rows)


def collect(ask, stage, j, arm, visible, feedback, cost, prefix=None):
    """Record one path using only visible examples, prior proposals and scalar scores."""

    def validated_request(q):
        row = ask(q)
        seconds = row.get("elapsed")
        if type(seconds) not in (int, float) or not 0 <= seconds < float("inf"):
            raise ValueError("invalid elapsed time at " + q["key"])
        for field in ("inputs", "tokens"):
            count = row.get(field)
            if count is not None and (type(count) is not int or count < 0):
                raise ValueError(f"invalid {field} at {q['key']}")
        return row

    prior = history(prefix) if prefix else []
    seen = {vector(expr, feedback) for expr, _ in prior}
    shown = list(prior) if arm == "continue" else []
    # The hidden restart incumbent belongs to the evaluator alone.
    pool = [f.best(prior)] if prior else []
    novel = 0
    steps = []
    records = []
    best = []
    reason = None
    for k in range(1, 4 if prefix else 9):
        q = ridge.request(stage, j, k, visible, shown)
        q.update(arm=arm, key=f"{stage}/{j}/{arm}/{k}")
        turn = k
        if prefix:
            q["prefix_digest"] = prefix["digest"]
            turn += 20
        q["body"]["options"]["seed"] = (
            3630000 + 10000 * (stage == "test") + 100 * j + turn
        )
        z = charge(validated_request, q, cost)
        records.append(z)
        expr, status = ridge.decode(z, q)
        if expr is None:
            reason = "interrupted"
            steps.append(dict(status=status))
            break
        values = vector(expr, feedback)
        loss = sum(abs(u - y) for u, (_, y) in zip(values, feedback, strict=True))
        shown.append((expr, loss))
        pool.append((expr, loss))
        new = values not in seen
        if prefix or k >= 6:
            novel += new
        seen.add(values)
        best.append(f.best(pool)[1])
        steps.append(dict(status=status, formula=expr, feedback=loss, new_vector=new))
        if not prefix and stage == "test" and (reason := exclusion(best, novel)):
            break
    selected, score = f.best(pool) if pool else (None, None)
    path = dict(
        steps=steps,
        valid=len(best),
        best=best,
        novel=novel,
        selected=selected,
        feedback=score,
        reason=reason,
    )
    if not prefix:
        # Bind the exact ordered requests and returned records, including cost.
        digest = sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()
        path.update(
            digest=digest,
            early_gain=best[0] - best[4] if len(best) >= 5 else None,
            late_gain=best[4] - best[-1] if len(best) > 5 else None,
        )
        if reason is None:
            path["reason"] = exclusion(best, novel) or "eligible"
    return path


def score_held(path, held):
    for s in path["steps"]:
        if s["status"] == "ok":
            s["held"] = f.error(s["formula"], held)
    path["held"] = f.error(path["selected"], held) if path["selected"] else None


def score_probe(probe, b8, h8, held):
    score_held(probe, held)
    g = b8 - probe["feedback"]
    d = h8 - probe["held"]
    # A tie with the incumbent or an earlier proposal is never adopted.
    losses = [b8, *[e for _, e in history(probe)]]
    retained = losses.index(min(losses))
    wins = [
        i
        for i, s in enumerate(probe["steps"], 1)
        if i != retained and s["status"] == "ok" and h8 - s["held"] >= 40
    ]
    probe.update(
        feedback_gain=g,
        held_gain=d,
        feedback_band=band(g, 8),
        held_band=band(d, 20),
        retained_turn=retained,
        rejected_held_wins=wins,
        reason=probe_reason(
            probe["feedback"], probe["held"], g, d, probe["novel"], probe["valid"]
        ),
    )


def audit(system, w):
    if len(w.witness) > 55 or f.error(w.witness, w.visible + w.feedback + w.held):
        raise ValueError("unattainable reference")
    pre = system["prefix"]
    score_held(pre, w.held)
    probes = system["probes"]
    for probe in probes.values():
        score_probe(probe, pre["feedback"], pre["held"], w.held)
    system["reason"] = pre["reason"]
    if pre["reason"] == "eligible":
        system["reason"] = joint(pre["held"], [b["reason"] for b in probes.values()])


def decision(reasons):
    lower = reasons.count("resists")
    upper = lower + reasons.count("interrupted")
    outcome = "positive" if lower >= 2 else "negative" if upper < 2 else "inconclusive"
    return dict(lower=lower, upper=upper, outcome=outcome)


def summarize(systems):
    reasons = [s["reason"] for s in systems]
    paired = [s["reason"] for s in systems if s["probes"]]
    return dict(
        **decision(reasons),
        omit=[decision(reasons[:j] + reasons[j + 1 :]) for j in range(len(systems))],
        branched=len(paired),
        conditional=dict(
            confirmed=paired.count("resists"),
            unresolved=paired.count("interrupted"),
            total=len(paired),
        )
        if paired
        else None,
    )


def run_stage(ask, stage, fixture):
    costs = {
        k: Counter(calls=0, inputs=0, tokens=0, seconds=0, missing_usage=0)
        for k in ("prefix", *ARMS)
    }
    worlds = []
    systems = []
    for j in range(len(LAWS[stage])):
        w = panels(stage, j, fixture=fixture)
        worlds.append(w)
        pre = collect(ask, stage, j, "prefix", w.visible, w.feedback, costs["prefix"])
        systems.append(dict(j=j, prefix=pre, probes={}))

    # All prefixes are fixed before the first probe. No held score influences eligibility.
    for system, w in zip(systems, worlds, strict=True):
        pre = system["prefix"]
        if pre["valid"] != 8 or (stage == "test" and pre["reason"] != "eligible"):
            continue
        j = system["j"]
        for arm in ARMS if j % 2 == 0 else ARMS[::-1]:
            probe = collect(ask, stage, j, arm, w.visible, w.feedback, costs[arm], pre)
            system["probes"][arm] = probe
            if stage == "dev" and probe["valid"] < 3:
                break
    for system, w in zip(systems, worlds, strict=True):
        audit(system, w)
    result = dict(
        systems=systems,
        arms={k: combine(c) for k, c in costs.items()},
        cost=combine(*costs.values()),
    )
    if stage == "test":
        result.update(summarize(systems))
    return result


def study(ask, *, fixture=False):
    dev = run_stage(ask, "dev", fixture)
    path = dev["systems"][0]
    passed = path["prefix"]["valid"] == 8 and all(
        path["probes"].get(a, {}).get("valid") == 3 for a in ARMS
    )
    test = run_stage(ask, "test", fixture) if passed else None
    return dict(
        outcome=test["outcome"] if passed else "inconclusive",
        passed=passed,
        dev=dev,
        test=test,
        test_calls=test["cost"]["calls"] if passed else 0,
        cost=combine(dev["cost"], test["cost"] if passed else {}),
    )


def replay(path=LOG, *, live=False, fixture=False):
    if live:
        path.parent.mkdir(parents=True, exist_ok=True)
    log = f.Recorder(path, live)
    result = study(log, fixture=fixture)
    if log.i != len(log.rows):
        raise ValueError("unexpected extra responses")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--log", type=Path, help="replay one initial-format log")
    cli.add_argument(
        "--live", action="store_true", help="collect missing requests locally"
    )
    args = cli.parse_args()
    if args.log is None and not args.live:
        from post_gain_check import receipt

        result = receipt()
    else:
        result = replay(args.log or LOG, live=args.live)
    print(json.dumps(result, indent=2))
