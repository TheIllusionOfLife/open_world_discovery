import json
from statistics import mean
from random import Random
from math import sqrt
from shake_lab import BLOCKS, split, mix, errors, evaluate
from shake_plateau import ROOT, saved
from shake_holdout import choices
from shake_withdraw import ARMS
from replication import MODEL, RUNTIME, VERSION

STREAMS = (
    "plateau",
    "controls",
    "voices",
    "diagnosis",
    "corrupt",
    "letters",
    "withdraw",
)


def check(key, x, y):
    if x != y:
        raise ValueError((key, x, y))


def ledger():
    cost = {}
    logs = {}
    for n in STREAMS:
        rows = [
            json.loads(line)
            for line in (ROOT / f"shake_{n}.jsonl").read_text().splitlines()
        ]
        logs[n] = {r["key"]: r for r in rows}
        check(n, len(logs[n]), len(rows))
        for r in rows:
            check(
                n,
                (r["body"]["model"], r["digest"], r["runtime"]),
                (MODEL, VERSION, RUNTIME),
            )
        totals = list(map(sum, zip(*(r["tokens"] for r in rows), strict=True)))
        doc = json.loads((ROOT / f"shake_{n}.json").read_text())
        check(n, (len(rows), totals), (doc["calls"], doc["tokens"]))
        cost[n] = dict(calls=len(rows), tokens=sum(totals))
    return cost, logs


def rebuild(logs, i, arm):
    first = [logs["plateau"][f"{i}/{j}"] for j in range(6)]
    stream = "controls" if arm in ("continue", "noise") else "letters"
    msg = logs[stream][f"{i}/{arm}"]
    after = [logs["withdraw"][f"{i}/{arm}/{j}"] for j in (8, 9)]
    for row in after:
        text = row["body"]["messages"][0]["content"]
        check("removed", "Incoming note (optional, may be wrong): \n" in text, True)
    current = "0"
    accepted = []
    duplicates = invalid = 0
    seen = set()
    for j, r in enumerate(first + [msg] + after, 1):
        x = r["raw"].strip().strip("`").strip() if r["reason"] == "stop" else ""
        try:
            loss = evaluate(i, x)
        except ValueError:
            invalid += 1
            continue
        key = x.replace(" ", "")
        duplicates += int(key in seen)
        seen.add(key)
        if loss < evaluate(i, current):
            current = x
            accepted.append(j)
    return dict(best=current, accepted=accepted, invalid=invalid, repeated=duplicates)


def pack(values, keys):
    d = {}
    for v, k in zip(values, keys, strict=True):
        total, count = d.get(k, (0, 0))
        d[k] = (total + v * v, count + 1)
    return list(d.values())


def reweight(packed, indices):
    n = sum(packed[0][j][1] for j in indices)
    return mean(sqrt(sum(group[j][0] for j in indices) / n) for group in packed)


def sensitivity(paths):
    keys = [mix(row) for row in split(0)[2]]
    k = len(set(keys))
    packs = {
        name: [pack(errors(i, expressions[i], True), keys) for i in BLOCKS]
        for name, expressions in paths.items()
    }
    rng = Random("heldout-shake-10")
    samples = [rng.choices(range(k), k=k) for _ in range(2000)]
    omitted = [[i for i in range(k) if i != j] for j in range(k)]

    def contrast(indices):
        ref = reweight(packs["personal"], indices)
        return {
            a: reweight(p, indices) - ref for a, p in packs.items() if a != "personal"
        }

    dist = [contrast(row) for row in samples]
    drop = [contrast(row) for row in omitted]
    summary = {}
    for a, d in contrast(range(k)).items():
        series = sorted(entry[a] for entry in dist)
        loo = [entry[a] for entry in drop]
        summary[a] = dict(
            delta=round(d, 6),
            interval=[round(series[j], 6) for j in (49, 1949)],
            without_one=[round(min(loo), 6), round(max(loo), 6)],
        )
    return summary


def run():
    costs, logs = ledger()
    paths = choices()
    records = {a: [rebuild(logs, i, a) for i in BLOCKS] for a in ARMS}
    for a, rs in records.items():
        check(a, [r["best"] for r in rs], paths[a])
    paths["always_slag"] = ["s*log(a)"] * 8
    paths["table"] = [r["best"] for r in saved("letters")["rows"]["table"]]
    return dict(
        calls=sum(r["calls"] for r in costs.values()),
        tokens=sum(r["tokens"] for r in costs.values()),
        sensitivity=sensitivity(paths),
        costs=costs,
        paths=records,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
