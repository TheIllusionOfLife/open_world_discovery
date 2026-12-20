"""Reconstruct from recorded strings without importing the study scorers."""

import json
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
from replication import MODEL, VERSION, RUNTIME

ROOT = Path(__file__).parent / "evidence"
LIMIT = 1200
STREAMS = (
    "execute",
    "compile",
    "practice",
    "replay",
    "address",
    "facts",
    "reject",
    "transfer",
    "portability",
)


def check(key, actual, expected):
    if actual != expected:
        raise ValueError((key, actual, expected))


def result(name):
    return json.loads((ROOT / f"cycle_{name}.json").read_text())


def score(truth, policy):
    true = []
    pre = []
    for state, signal, noise, frozen in product(range(2), repeat=4):
        sensors = {truth[state]: signal, ("R" if truth[state] == "L" else "L"): noise}
        true.append(sensors[policy[state]] == signal)
        pre.append(sensors[policy[frozen]] == signal)
    return mean(true), mean(pre)


def ledger():
    usage = {}
    streams = {}
    for name in STREAMS:
        rows = [
            json.loads(line)
            for line in (ROOT / f"cycle_{name}.jsonl").read_text().splitlines()
        ]
        table = {r["key"]: r for r in rows}
        check(name, len(table), len(rows))
        for r in rows:
            check(
                name,
                (r["body"]["model"], r["digest"], r["runtime"]),
                (MODEL, VERSION, RUNTIME),
            )
            if sum(r["tokens"]) >= 2048:
                raise ValueError("context")
        usage[name] = dict(
            calls=len(rows),
            tokens=list(map(sum, zip(*(r["tokens"] for r in rows), strict=True))),
        )
        for k, v in usage[name].items():
            check((name, k), v, result(name)[k])
        streams[name] = table
    return usage, streams


def note(row):
    return row["raw"].strip() if row["reason"] == "stop" else ""


def paths(streams):
    paths = {}
    decomposition = result("adapt")
    for name in ("practice", "replay", "address", "facts"):
        true = []
        pre = []
        data = result(name)["result"]
        check(name, len(data["cases"]), 24)
        for i, c in enumerate(data["cases"]):
            block, seen = divmod(i, 2)
            truth = ("LL", "LR", "RL", "RR")[block % 4]
            check("order", (c["block"], c["seen"]), (block, seen))
            if name in ("address", "replay"):
                recipient = seen if name == "address" else 1 - seen
                source = streams["replay"][f"{block}/{recipient}/teacher"]
                check(name, note(source), c["note"])
            row = streams[name][f"{block}/{seen}/write"]
            check(
                "transmission",
                "Untrusted note: " + c["note"] + "\n"
                in row["body"]["messages"][0]["content"],
                True,
            )
            p = note(row)
            valid = len(p) == 2 and set(p) <= set("LR")
            p = p if valid else "LL"
            check(name, (p, valid), (c["policy"], c["valid"]))
            a, b = score(truth, p)
            check(name, a, c["accuracy"])
            true.append(a)
            pre.append(b)
        check(name, mean(true), data["accuracy"])
        gain = mean(a - b for a, b in zip(true, pre, strict=True))
        if name != "facts":
            check(name, gain, decomposition[name]["gain"])
        paths[name] = dict(
            correct=round(sum(4 * a - 2 for a in true)),
            accuracy=mean(true),
            pre=mean(pre),
            gain=gain,
        )
    return paths


def invariant(menus):
    return {col[0] for col in zip(*menus, strict=True) if len(set(col)) == 1}


def position_check(stream):
    """Audit the actual prompts. Agreement cannot resolve an unmoved option."""
    separated = dict(practice=0, replay=0)
    unresolved = separated.copy()
    for arm in separated:
        for i in range(24):
            keys = [f"{arm}/{i}/{rev}" for rev in (0, 1)]
            if all(key not in stream for key in keys):
                continue
            menus = []
            decisions = []
            for key in keys:
                r = stream[key]
                lines = r["body"]["messages"][0]["content"].splitlines()[1:4]
                check("labels", [line[:2] for line in lines], ["A ", "B ", "C "])
                menu = [line[2:] for line in lines]
                menus.append(menu)
                label = json.loads(r["raw"])
                decisions.append(menu["ABC".index(label)])
            if decisions[0] != decisions[1] or decisions[0].startswith(
                "no transferable"
            ):
                continue
            if decisions[0] in invariant(menus):
                unresolved[arm] += 1
            else:
                separated[arm] += 1
    return dict(unresolved=unresolved, separated=separated)


def run():
    usage, streams = ledger()
    calls = sum(r["calls"] for r in usage.values())
    if calls > LIMIT:
        raise ValueError("budget")
    correct = Counter()
    for key, row in streams["execute"].items():
        _, wire, state, order = key.split("/")
        answer = json.loads(row["raw"])
        target = int(wire) ^ int(state) ^ int(order[1])
        if answer == "AB"[target]:
            correct[key[:-3]] += 1
    calibration = sum(v == 8 for v in correct.values())
    check("calibration", calibration, result("execute")["result"]["robust"])
    letters = Counter(json.loads(r["raw"]) for r in streams["transfer"].values())
    check("transfer", letters, {"A": 64})
    summary = paths(streams)
    return dict(
        calls=calls,
        tokens=sum(sum(r["tokens"]) for r in usage.values()),
        calibration=calibration,
        transfer=letters,
        paths=summary,
        portability=position_check(streams["portability"]),
        usage=usage,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
