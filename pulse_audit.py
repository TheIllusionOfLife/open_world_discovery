import json
from collections import Counter
from pulse_domains import loss, IDS
from pulse_influence import saved
from pulse_swap import note
from pulse_novelty import CARDS, CHAT
from pulse_rule import message, candidates
from pulse_readers import NOTES
from pulse_onset import read, start, profile, update
from pulse_lessons import valid
from shake_plateau import ROOT
from shake_audit import check
from replication import MODEL, VERSION, RUNTIME

STREAMS = "onset closed once repeat rotate timing chatter readers mask after lessons cross swap withdraw rule".split()


def cost(rows, doc):
    tokens = list(map(sum, zip(*(r["tokens"] for r in rows), strict=True)))
    check("cost", (len(rows), tokens), (doc["calls"], doc["tokens"]))
    return dict(
        calls=len(rows), tokens=tokens, stops=dict(Counter(r["reason"] for r in rows))
    )


def verify_note(text, expected):
    check("note", text.split("Optional note: ")[1].split("\nGive ONLY")[0], expected)


def ledger():
    logs = {}
    costs = {}
    for n in STREAMS:
        rows = list(
            map(json.loads, (ROOT / f"pulse_{n}.jsonl").read_text().splitlines())
        )
        costs[n] = cost(rows, json.loads((ROOT / f"pulse_{n}.json").read_text()))
        for r in rows:
            check(
                n,
                (r["body"]["model"], r["digest"], r["runtime"]),
                (MODEL, VERSION, RUNTIME),
            )
            logs[n, r["key"]] = r
    check("budget", len(logs), 480)
    check("keys", sum(v["calls"] for v in costs.values()), len(logs))
    return costs, logs


def sequence(a, i):
    def steps(n, lo, hi):
        return [(n, f"{i}/{j}") for j in range(lo, hi + 1)]

    initial = steps("onset", 1, 4)
    if a in ("closed", "once", "chatter"):
        return initial + steps(a, 5, 8)
    if a in ("repeat", "rotate"):
        return initial + steps("once", 5, 6) + steps(a, 7, 8)
    if a == "timing":
        return initial + steps("closed", 5, 5) + steps(a, 6, 8)
    if a == "routed":
        return sequence("rotate" if i in read("onset")["stalled"] else "timing", i)
    if a.startswith(("first_", "transfer_")):
        prefix, arm = a.split("_", 1)
        n = 1 if prefix == "first" else 3
        if arm == "blank":
            return steps("onset", 1, n)
        src = "swap" if arm.startswith("shift_") or arm == "teacher" else "cross"
        return [(src, f"{arm.removeprefix('shift_')}/{i}")] + [
            ("withdraw", f"{arm}/{i}/{j}") for j in range(2, n + 1)
        ]
    if a.endswith(("9", "10")):
        arm = a.rstrip("019")
        base = "closed" if arm == "erase" else arm
        prev = sequence(base, i)
        return prev + [
            ("after", f"{arm}/{i}/{j}")
            for j in range(len(prev) + 1, (11 if a.endswith("10") else 10))
        ]
    if a == "visible":
        return sequence("closed", i) + steps("readers", 9, 9)
    if a == "simple":
        return [("formula", x) for x in candidates(i)]
    if a == "direct":
        t = start(i)
        for x, _ in read("closed")["states"][i]["log"]:
            t = update(t, x)
        table = profile(t)
        x = max(table, key=lambda k: abs(table[k][0] + table[k][2] - 2 * table[k][1]))
        return sequence("closed", i) + [("formula", f"{x}*{x}")]
    stream = "mask" if a in ("swapped", "hidden_swap", "hidden") else "rule"
    return sequence("closed", i) + [(stream, f"{a}/{i}")]


def source(n, key, i, j, logs):
    arm = key.split("/")[0]
    if n in ("once", "repeat", "rotate", "timing"):
        if j == (6 if n == "timing" else 5):
            return "analogy", CARDS[i % 4]
        if j == (8 if n == "timing" else 7) and n != "once":
            return "analogy", CARDS[(i + int(n != "repeat")) % 4]
    if n == "chatter" and j in (5, 7):
        return "chat", CHAT[(i + int(j == 7)) % 2]
    if n in ("readers", "mask"):
        return "letter", NOTES[i // 4 * 4 + (i + (2 if "swap" in arm else 0)) % 4]
    if n == "rule":
        return "instruction", message("tutor" in arm, "rule" in arm)
    if n in ("cross", "swap"):
        if arm == "teacher":
            return "instruction", note("teacher", i)
        other = (1 - i // 4) * 4 + (i + int(n == "swap")) % 4
        lesson = logs["lessons", f"{arm}/{other}"]["raw"].strip()
        check("form", valid(lesson), True)
        return "gemma", lesson
    return "none", ""


def run():
    costs, logs = ledger()
    origins = {}
    table = saved()
    for a, path in table["paths"].items():
        for i in IDS:
            best = "0"
            value = 100
            for j, (n, key) in enumerate(sequence(a, i), 1):
                if n == "formula":
                    x = key
                else:
                    r = logs[n, key]
                    origin, expected = source(n, key, i, j, logs)
                    origins[n, key] = origin
                    verify_note(r["body"]["messages"][0]["content"], expected)
                    x = (
                        r["raw"].strip().strip("`").strip()
                        if r["reason"] == "stop"
                        else ""
                    )
                try:
                    dev = round(100 * loss(i, x) / loss(i, "0"), 6)
                except ValueError:
                    continue
                if dev < value:
                    value, best = dev, x
            check((a, i), best, path[i])
            check(
                "held",
                round(100 * loss(i, best, True) / loss(i, "0", True), 6),
                table["scores"][a]["tracks"][i],
            )
    check(
        "coverage",
        set(logs) - set(origins),
        {key for key in logs if key[0] == "lessons"},
    )
    return dict(
        calls=len(logs),
        tokens=list(map(sum, zip(*(r["tokens"] for r in logs.values()), strict=True))),
        origins=dict(Counter(origins.values())),
        lessons=costs["lessons"]["calls"],
        reconstructed=8 * len(table["paths"]),
        streams=costs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
