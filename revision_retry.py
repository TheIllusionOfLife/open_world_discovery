"""Compare a single revision with a reserved brief attempt. Offline by default."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random

import revision_scope as r

LOG = Path(__file__).parent / "evidence/revision_retry.jsonl"
MODES = ("single", "reserve")
LAWS = (
    ("a*c+abs(b-c)", "b*c-abs(a)"),
    ("max(c-a,a*b)", "min(b+c,c*a)"),
    ("abs(a-c)*b-c", "abs(b+c)*a+b"),
    ("b*max(a,c)-c", "a*min(b,c)+b"),
)
DEV = ("a*c+abs(b)", "a+max(b,c)")


def panels(j, *, development=False):
    seed = 88210 + j if development else f"463/retry/{j}"
    xs = Random(seed).sample(list(product(range(-3, 4), repeat=3)), 244)
    rows = []
    for i, (a, b, c) in enumerate(xs):
        d = i % 2
        labels = (
            (a * c + abs(b), a + max(b, c))
            if development
            else (
                (a * c + abs(b - c), b * c - abs(a)),
                (max(c - a, a * b), min(b + c, c * a)),
                (abs(a - c) * b - c, abs(b + c) * a + b),
                (b * max(a, c) - c, a * min(b, c) + b),
            )[j]
        )
        rows.append(((a, b, c, d), labels[d]))
    return rows[:20], rows[20:84], rows[84:]


def target(sums):
    return int(sums[1] > sums[0])


def brief(j, k, shown, pair, sums, seed):
    d = target(sums)
    table = "\n".join(" ".join(map(str, (*x[:3], y))) for x, y in shown if x[3] == d)
    prompt = (
        f"""One quick local repair. Change the current expression for this state. Propose just one plausible small edit immediately; no explanation. The evaluator will do the arithmetic. Current expression: {pair[d]}. Mean absolute error on other rows: {sums[d] / 32}.
Use a,b,c (integers -3 to 3), single-digit integers, +,-,*, parentheses, abs(x), min(x,y), max(x,y). Python expression up to 55 characters. No division, powers, comparisons or assignments. Return the revised expression under JSON key formula.
a b c y
"""
        + table
    )
    q = r.f.b.request(f"{j}/brief/{k}", prompt, None)
    q["body"]["options"].update(num_predict=1024, seed=seed)
    q["body"]["format"] = r.f.SCHEMA
    return q


def decode_brief(z, q, pair, sums):
    reason = r.f.completion_failure(z, q)
    if reason is not None:
        return None, reason
    try:
        obj = json.loads(z["raw"], object_pairs_hook=r.unique_keys)
    except (ValueError, TypeError, RecursionError):
        return None, "format"
    if not isinstance(obj, dict) or set(obj) != {"formula"}:
        return None, "format"
    update = dict.fromkeys(r.STATES, "")
    update[r.STATES[target(sums)]] = obj["formula"]
    return r.apply_edit(update, "partial", pair)


def charge(ask, q, cost):
    z = ask(q)
    if z["request"] != q:
        raise ValueError("request drift at " + q["key"])
    n = z.get("inputs")
    m = z.get("tokens")
    if m is not None and m > q["body"]["options"]["num_predict"]:
        raise ValueError("generation budget exceeded at " + q["key"])
    cost.update(
        calls=1,
        inputs=n or 0,
        tokens=m or 0,
        seconds=z["elapsed"],
        missing_usage=int(not n or not m),
    )
    return z


def eligible(z):
    n = z.get("inputs")
    return (
        z["reason"] == "length"
        and "http_status" not in z
        and type(z.get("tokens")) is int
        and z["tokens"] == 3072
        and type(n) is int
        and 0 < n <= 8192 - 3072
        and 0 <= z["elapsed"] < 900
        and z.get("context") == 8192
        and r.f.context(z["observed"], z["after"]) == 8192
    )


def attempt(ask, j, mode, k, shown, feedback, history, pair, scores, costs):
    arm = "start" if mode == "start" else "partial"
    seed = 3373000 + 100 * j + k
    q = r.make_request(j, arm, k, shown, history, pair, scores)
    q["key"] = f"{j}/{mode}/{k}"
    q["body"]["options"].update(
        seed=seed, num_predict=3072 if mode == "reserve" else 4096
    )
    z = charge(ask, q, costs[mode])
    proposal, status = r.decode(z, q, pair)
    primary = status
    retry = mode == "reserve" and eligible(z)
    if retry:
        follow = brief(j, k, shown, pair, scores, seed + 10000)
        response = charge(ask, follow, costs["brief"])
        proposal, status = decode_brief(response, follow, pair, scores)
    step, new, values = r.retain(arm, proposal, status, feedback, pair, scores)
    step.update(
        primary=primary,
        primary_tokens=z.get("tokens"),
        rescued_state=target(scores) if retry else None,
    )
    return step, new, values


def search(ask, j, shown, feedback, costs):
    fallback = ["0", "0"]
    first, pair, sums = attempt(
        ask,
        j,
        "start",
        1,
        shown,
        feedback,
        [],
        fallback,
        r.loss(fallback, feedback),
        costs,
    )
    task = dict(j=j, start=first, initial=pair, initial_feedback=sums)
    for mode in MODES:
        task[mode] = dict(selected=pair, feedback=sums, steps=[])
    for k in range(2, 6):
        for mode in MODES if (j + k) % 2 == 0 else MODES[::-1]:
            path = task[mode]
            history = [first, *path["steps"]]
            step, path["selected"], path["feedback"] = attempt(
                ask,
                j,
                mode,
                k,
                shown,
                feedback,
                history,
                path["selected"],
                path["feedback"],
                costs,
            )
            path["steps"].append(step)
    return task


def combine(*costs):
    total = Counter()
    for c in costs:
        total.update(c)
    total["seconds"] = round(total["seconds"], 4)
    return total


def study(ask, *, development=False):
    costs = {
        k: Counter(calls=0, seconds=0, inputs=0, tokens=0, missing_usage=0)
        for k in ("start", *MODES, "brief")
    }
    tasks = []
    tests = []
    for j in range(4):
        shown, feedback, held = panels(j, development=development)
        tasks.append(search(ask, j, shown, feedback, costs))
        tests.append(held)
    # No held scores and no transfer between policies during proposal collection.
    for j, t in enumerate(tasks):
        r.validate(t, tests[j], DEV if development else LAWS[j], modes=MODES)
        for mode in MODES:
            path = t[mode]
            path["clean"] = path["all_five"] and all(
                z["primary"] == "ok" for z in path["steps"]
            )
            path["candidate"] &= path["clean"]
    arms = {}
    for mode in MODES:
        pieces = [costs["start"], costs[mode]]
        if mode == "reserve":
            pieces.append(costs["brief"])
        a = r.tally(tasks, mode, combine(*pieces))
        a["clean"] = sum(t[mode]["clean"] for t in tasks)
        a["primary_statuses"] = Counter(
            s["primary"] for t in tasks for s in t[mode]["steps"]
        )
        arms[mode] = a
    attempts = [
        s
        for t in tasks
        for s in t["reserve"]["steps"]
        if s["rescued_state"] is not None
    ]
    valid = [s for s in attempts if s["status"] == "ok"]
    rescue = dict(
        triggered=len(attempts),
        valid=len(valid),
        changed=sum(any(z["changed"]) for z in valid),
        accepted=sum(z["accepted"] for z in valid),
    )
    late = sum(
        s["status"] == "ok" and s["primary_tokens"] > 3072
        for t in tasks
        for s in t["single"]["steps"]
    )
    p, w = arms["reserve"], arms["single"]
    diff = p["complete"] - w["complete"]
    delta = p["held"] - w["held"]
    omit = [
        dict(
            completion=diff - t["reserve"]["complete"] + t["single"]["complete"],
            held=delta - sum(t["reserve"]["held"]) + sum(t["single"]["held"]),
        )
        for t in tasks
    ]
    return dict(
        outcome="positive"
        if r.passes(p["complete"], w["complete"], delta)
        else "negative",
        completion_difference=diff,
        held_difference=delta,
        omit=omit,
        rescue=rescue,
        single_late=late,
        arms=arms,
        cost=combine(*costs.values()),
        physical_costs={k: combine(v) for k, v in costs.items()},
        tasks=tasks,
    )


def replay(path=LOG, *, live=False, development=False):
    if live:
        path.parent.mkdir(parents=True, exist_ok=True)
    log = r.f.Recorder(path, live)
    answer = study(log, development=development)
    if log.i != len(log.rows):
        raise ValueError("unexpected extra responses")
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, default=LOG)
    parser.add_argument(
        "--live", action="store_true", help="collect requests locally if missing"
    )
    args = parser.parse_args()
    print(json.dumps(replay(args.log, live=args.live), indent=2))
