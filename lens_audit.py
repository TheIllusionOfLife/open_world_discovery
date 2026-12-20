from collections import Counter
from functools import cache
from math import sqrt
from itertools import combinations
import json
from lens_start import read, avg, start
from lens_world import COLS, SOURCE, TARGET, FIELD, score, errors, parts
from lens_direct import columns
from lens_lesson import valid
from shake_audit import check, pack
from shake_plateau import ROOT
from replication import MODEL, VERSION, RUNTIME

STREAMS = "limit length trace start reset miss sample shuffle pairs corners after lesson transfer route field".split()


def check_cost(rows, doc):
    totals = list(map(sum, zip(*(r["tokens"] for r in rows), strict=True)))
    check("cost", (len(rows), totals), (doc["calls"], doc["tokens"]))
    return dict(calls=len(rows), tokens=totals)


def ledger():
    costs = {}
    logs = {}
    for n in STREAMS:
        rows = list(
            map(json.loads, (ROOT / f"lens_{n}.jsonl").read_text().splitlines())
        )
        costs[n] = check_cost(rows, json.loads((ROOT / f"lens_{n}.json").read_text()))
        for r in rows:
            check(
                n,
                (r["body"]["model"], r["digest"], r["runtime"]),
                (MODEL, VERSION, RUNTIME),
            )
            if (n, r["key"]) in logs:
                raise ValueError("duplicate")
            logs[n, r["key"]] = r
    check("budget", len(logs), 500)
    return logs, costs


def pick(i, expressions):
    current = 100
    winner = "0"
    for x in expressions:
        try:
            value = score(i, x)
        except ValueError:
            continue
        if value < current:
            current, winner = value, x
    return winner


def raw(r):
    return r["raw"].strip() if r["reason"] == "stop" else ""


def verify_messages(logs):
    counts = Counter()
    for (n, key), r in logs.items():
        if n not in ("transfer", "route", "field", "after"):
            continue
        fields = key.split("/")
        a = fields[0]
        i = int(fields[1])
        text = r["body"]["messages"][0]["content"]
        message = text.split("\nMessage: ")[1].split("\nReturn ONLY")[0]
        if n == "after" or a == "blank":
            check("absent", message, "")
            counts["removed" if n == "after" else "blank"] += 1
        elif a in ("none", "plain", "tested"):
            j = i - (24 if n == "field" else 12)
            if n == "route":
                j = j // 4 * 4 + (j + 1) % 4
            msg = raw(logs["lesson", f"{a}/{j}"])
            check("lesson", message, msg if valid(msg) else "")
            counts["lesson"] += 1
        else:
            check("field report", len(message.splitlines()), 5)
            counts["field_report"] += 1
    return dict(counts)


def proposals(section, a, i, logs):
    def get(n, key):
        return raw(logs[n, key]).strip("`").strip()

    if a.startswith("direct_"):
        kind = a[7:]
        if section == "field":
            return (
                [x + "*" + y for x, y in combinations(COLS, 2)]
                if kind == "selected"
                else ["*".join(kind)]
            )
        t = read("start")["states"][i] if section == "source" else start(i)
        v = "c*s" if kind == "first" else "*".join(COLS[k] for k in columns(t))
        return (proposals(section, "base", i, logs) if section == "source" else []) + [
            v
        ]
    if section == "target":
        return [
            get(
                "route" if a.startswith("shift_") else "transfer",
                f"{a.removeprefix('shift_')}/{i}",
            )
        ]
    if section == "field":
        return [get("field", f"{a}/{i}")]
    history = [get("start", f"{i}/{j}") for j in range(1, 5)]
    if a == "base":
        return history
    if a.startswith("after_"):
        arm = a[6:]
        prev = {
            "none": "hidden",
            "mechanic": "pairs_mechanic",
            "inspector": "corners_inspector",
        }[arm]
        return proposals(section, prev, i, logs) + [
            get("after", f"{arm}/{i}/{j}") for j in (6, 7)
        ]
    if "_" in a:
        stream, key = a.split("_", 1)
    else:
        stream, key = ("reset" if a in ("shown", "hidden") else a), a
    return history + [get(stream, f"{key}/{i}")]


def verify_scores(logs):
    h = read("holdout")
    count = 0
    for section, ids in [("source", SOURCE), ("target", TARGET), ("field", FIELD)]:
        for a, xs in h["paths"][section].items():
            for j, i in enumerate(ids):
                x = pick(i, proposals(section, a, i, logs))
                check((section, a, i), x.replace(" ", ""), xs[j].replace(" ", ""))
                check("held", score(i, x, True), h["scores"][section][a]["tracks"][j])
                count += 1
    return count


def sensitivity(d):
    tasks = [avg(d[:i] + d[i + 1 :]) for i in range(len(d))]
    groups = [avg(v for i, v in enumerate(d) if i % 4 != k) for k in range(4)]
    return dict(
        drop_task=[min(tasks), max(tasks)], drop_family=[min(groups), max(groups)]
    )


@cache
def omissions(i, a):
    rows = parts(i)[2]
    keys = [r[:4] for r in rows]
    x = read("holdout")["paths"]["field"][a][i - 24]

    def calc(expr):
        groups = pack(errors(i, expr, True), keys)
        total = sum(v for v, n in groups)
        return [round(sqrt((total - v) / (len(keys) - n)), 6) for v, n in groups]

    return [round(100 * p / q, 6) for p, q in zip(calc(x), calc("0"), strict=True)]


def field_range(first, a, b):
    diffs = []
    for i in range(first, first + 4):
        check("paired", parts(i)[2], parts(first)[2])
        diffs.append(
            [
                round(y - x, 6)
                for x, y in zip(omissions(i, a), omissions(i, b), strict=True)
            ]
        )
    values = [avg(d) for d in zip(*diffs, strict=True)]
    return [min(values), max(values)]


def run():
    logs, costs = ledger()
    return dict(
        calls=len(logs),
        tokens=list(map(sum, zip(*(r["tokens"] for r in logs.values()), strict=True))),
        reconstructed=verify_scores(logs),
        messages=verify_messages(logs),
        field={
            a: {k: field_range(i, a, "blank") for k, i in [("auto", 24), ("wine", 28)]}
            for a in ("tester", "tested", "direct_selected")
        },
        synthetic={
            a: sensitivity(r["tracks"])
            for a, r in read("holdout")["contrasts"].items()
            if not a.startswith("field/")
        },
        costs=costs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
