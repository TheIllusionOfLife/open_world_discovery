"""Solo expression discovery on new tasks. Replay never contacts a model."""

import argparse
import ast
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
import json
import operator
from pathlib import Path
from random import Random
import re

import band_transfer as b
from brief_exchange import Session, context

LOG = Path(__file__).parent / "evidence/formula_stall.jsonl"
SCHEMA = {
    "type": "object",
    "properties": {"formula": {"type": "string"}},
    "required": ["formula"],
    "additionalProperties": False,
}
INSTRUCTIONS = """You're proposing a candidate for the next round of iterative symbolic regression. Make a quick guess, the evaluator will do all the arithmetic. No need to solve exactly in one round. Minimize mean absolute error on other rows. The data are noiseless.
Write a formula for y using variables a b c d (integers -2 to 2), integer literals 0 to 9, parentheses, +, -, *, abs(x), min(x,y), max(x,y). No division, powers, assignments or comparisons. Use Python syntax, up to 120 characters. Return one JSON object with key formula.
a b c d y
"""
FAMILIES = ("distance_and_product", "larger_of_two", "scaled_distance")
BRANCHES = ("continue", "reset")


@lru_cache(maxsize=512)
def tree(src):
    if (
        len(src) > 120
        or not re.fullmatch(r"[a-z0-9 ()+*,\-]+", src)
        or re.search(r"\d\d", src)
    ):
        raise ValueError("unsupported formula text")
    try:
        return ast.parse(src.strip(), mode="eval").body
    except SyntaxError as exc:
        raise ValueError("invalid formula") from exc


def evaluate(src, x):
    """Interpret only expression nodes. Never execute model-provided Python."""

    def walk(node):
        match node:
            case ast.Name(id=k) if k in ("a", "b", "c", "d"):
                return x["abcd".index(k)]
            case ast.Constant(value=v) if type(v) is int and 0 <= v <= 9:
                return v
            case ast.UnaryOp(op=ast.USub(), operand=v):
                return -walk(v)
            case ast.UnaryOp(op=ast.UAdd(), operand=v):
                return walk(v)
            case ast.BinOp(left=a, op=op, right=b) if type(op) in (
                ast.Add,
                ast.Sub,
                ast.Mult,
            ):
                return {
                    ast.Add: operator.add,
                    ast.Sub: operator.sub,
                    ast.Mult: operator.mul,
                }[type(op)](walk(a), walk(b))
            case ast.Call(func=ast.Name(id="abs"), args=[v], keywords=[]):
                return abs(walk(v))
            case ast.Call(func=ast.Name(id=k), args=vs, keywords=[]) if (
                k in ("min", "max") and len(vs) >= 2
            ):
                return (min if k == "min" else max)(walk(z) for z in vs)
        raise ValueError("outside formula grammar")

    return walk(tree(src))


def error(src, panel):
    return sum(abs(evaluate(src, x) - y) for x, y in panel)


@dataclass(frozen=True)
class World:
    witness: str
    visible: tuple
    feedback: tuple
    held: tuple


def world(j, *, development=False):
    names = list("abcd")
    if development:
        rng = Random(440 + j)
        signs = (1, 1)
        family = j % 3
    else:
        rng = Random("463/formula/" + str(j))
        rng.shuffle(names)
        signs = (rng.choice((1, -1)), rng.choice((1, -1)))
        family = j // 2
    p, q, r, s = names
    qsym = q if signs[0] == 1 else f"(-{q})"
    ssym = s if signs[1] == 1 else f"(-{s})"
    expr = (
        f"abs({p}-{qsym})+{r}*{ssym}" if development else f"abs({p}+{qsym})+{r}*{ssym}",
        f"max({p}*{qsym},{r}+{ssym})",
        f"abs({p}-{qsym})*{r}+{ssym}",
    )[family]

    def label(x):
        a, b, c, d = (x["abcd".index(k)] for k in names)
        b *= signs[0]
        d *= signs[1]
        return (
            abs(a - b if development else a + b) + c * d,
            max(a * b, c + d),
            abs(a - b) * c + d,
        )[family]

    inputs = rng.sample(list(product(range(-2, 3), repeat=4)), 248)
    rows = tuple((x, label(x)) for x in inputs)
    return World(expr, rows[:24], rows[24:88], rows[88:])


def request(j, arm, k, visible, history):
    table = "\n".join(" ".join(map(str, (*x, y))) for x, y in visible)
    prev = "\n".join(f"{v} -> {e / 64:g}" for v, e in history)
    prompt = (
        INSTRUCTIONS
        + table
        + "\nProposals and mean absolute errors so far: "
        + (prev or "none")
    )
    req = b.request(f"{j}/{arm}/{k}", prompt, None)
    req["body"]["format"] = SCHEMA
    req["body"]["options"]["seed"] += 100 * j + k + (0 if arm == "start" else 5)
    return req


class Recorder(Session):
    def _record_attempt(self, row):
        # Transport errors may contain an entire, unparsed chat envelope.
        if "http_status" in row or row["reason"] not in ("stop", "length"):
            row["raw"] = ""
        super()._record_attempt(row)

    @staticmethod
    def check_pin():
        if b.h.api(b.PORT, "version")["version"] != b.VERSION or not any(
            x["name"] == b.MODEL
            and x["digest"] == b.DIGEST
            and not x.get("remote_host")
            for x in b.h.api(b.PORT, "tags")["models"]
        ):
            raise ValueError("unexpected local model or runtime")

    def __call__(self, req):
        if self.i == len(self.rows):
            if not self.live:
                raise ValueError("missing response " + req["key"])
            self.check_pin()
            self.send(req, port=b.PORT)
        row = self.rows[self.i]
        self.i += 1
        return row


def completion_failure(row, req):
    """Validate the recorded transport and budget before decoding the study schema."""
    if row["request"] != req:
        raise ValueError("request drift at " + req["key"])
    if row["elapsed"] >= 900:
        return "timeout"
    reason = row["reason"]
    if reason != "stop":
        if "http_status" in row or reason in ("length", "timeout", "failed"):
            return reason
        return "unexpected_completion"
    if row.get("context") != 8192 or context(row["observed"], row["after"]) != 8192:
        return "context"
    n, m = row.get("inputs"), row.get("tokens")
    if (
        type(n) is not int
        or type(m) is not int
        or min(n, m) <= 0
        or m > 4096
        or n + m > 8192
    ):
        return "usage"
    return None


def decode(row, req):
    failure = completion_failure(row, req)
    if failure is not None:
        return None, failure
    try:
        obj = json.loads(row["raw"])
        if (
            type(obj) is not dict
            or set(obj) != {"formula"}
            or not isinstance(obj["formula"], str)
        ):
            return None, "format"
        src = obj["formula"]
        evaluate(src, (0, 0, 0, 0))
    except (ValueError, RecursionError):
        return None, "formula"
    return src, "ok"


def best(history):
    return min(history, key=lambda pair: pair[1])


def exclusion(errs):
    if min(errs) < 64:
        return "low_room"
    if len(errs) > 2 and min(errs[:2]) - min(errs) >= 8:
        return "moving"
    return None


def recovered(feedback_gain, held_gain):
    return feedback_gain >= 16 or held_gain >= 40


def collect(w, j, arm, start, ask, cost):
    trials = []
    history = [] if arm == "reset" else list(start)
    for k in range(1, 6 if arm == "start" else 4):
        q = request(j, arm, k, w.visible, history)
        row = ask(q)
        src, status = decode(row, q)
        cost.update(
            calls=1,
            seconds=row["elapsed"],
            inputs=row.get("inputs") or 0,
            tokens=row.get("tokens") or 0,
            missing_usage=int(not row.get("inputs") or not row.get("tokens")),
        )
        if src is None:
            return dict(trials=trials, status="invalid", failure=status)
        point = (src, error(src, w.feedback))
        history.append(point)
        trials.append(point)
        if arm == "start" and (why := exclusion([e for _, e in trials])):
            return dict(trials=trials, status=why)
    return dict(trials=trials, status="complete")


def audit(w, run):
    if error(w.witness, w.feedback) or error(w.witness, w.held):
        raise ValueError("unattainable reference")
    start = run["start"]
    if start["status"] != "complete":
        return "unresolved" if start["status"] == "invalid" else start["status"]
    frozen = best(start["trials"])
    held = error(frozen[0], w.held)
    start.update(selected=frozen, held=held)
    escaped = False
    missing = False
    for arm in BRANCHES:
        path = run[arm]
        pick = best([frozen, *path["trials"]])
        gain = frozen[1] - pick[1]
        path.update(selected=pick, feedback_gain=gain)
        if path["status"] == "invalid":
            missing = True
            escaped |= gain >= 16
        else:
            score = error(pick[0], w.held)
            path.update(held=score, held_gain=held - score)
            path["recovered"] = recovered(gain, held - score)
            escaped |= path["recovered"]
    if held < 160:
        return "low_held_room"
    if escaped:
        return "recovered"
    return "unresolved" if missing else "persistent"


def study(ask, *, development=False):
    """Complete all model choices first. Never query held scores during search."""
    worlds = [world(j, development=development) for j in range(6)]
    costs = {arm: Counter() for arm in ("start", *BRANCHES)}
    runs = []
    local = []
    for j, w in enumerate(worlds):
        start = collect(w, j, "start", [], ask, costs["start"])
        runs.append(
            dict(j=j, family=FAMILIES[j % 3 if development else j // 2], start=start)
        )
        if start["status"] == "complete":
            local.append(j)
    for j in local:
        run = runs[j]
        for arm in BRANCHES if j % 2 == 0 else BRANCHES[::-1]:
            run[arm] = collect(
                worlds[j], j, arm, run["start"]["trials"], ask, costs[arm]
            )
    for w, run in zip(worlds, runs, strict=True):
        run["result"] = audit(w, run)

    def ids(key):
        return [r["j"] for r in runs if r["result"] == key]

    persistent, unresolved = ids("persistent"), ids("unresolved")

    def passes(indices):
        return len(indices) >= 3 and len({runs[j]["family"] for j in indices}) >= 2

    outcome = (
        "positive"
        if passes(persistent)
        else "inconclusive"
        if passes(persistent + unresolved)
        else "negative"
    )
    for row in costs.values():
        row["seconds"] = round(row["seconds"], 4)
    return dict(
        outcome=outcome,
        local=local,
        persistent=persistent,
        unresolved=unresolved,
        counts=Counter(r["result"] for r in runs),
        drop_family=[sum(runs[i]["family"] != k for i in persistent) for k in FAMILIES],
        calls=sum(r["calls"] for r in costs.values()),
        costs=costs,
        runs=runs,
    )


def replay(path=LOG, *, development=False, live=False):
    if live:
        path.parent.mkdir(parents=True, exist_ok=True)
    log = Recorder(path, live)
    answer = study(log, development=development)
    if log.i != len(log.rows):
        raise ValueError("unexpected extra responses")
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="append missing requests to this log on the local endpoint",
    )
    parser.add_argument("--log", type=Path, default=LOG)
    opts = parser.parse_args()
    print(json.dumps(replay(opts.log, live=opts.live), indent=2))
