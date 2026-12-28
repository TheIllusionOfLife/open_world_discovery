"""Hold a recipient's own lookup fixed while changing execution on new batches."""

from hashlib import sha256
from random import Random
import sys
import json
from route_memory import ROOT, ARMS, replay
import route_memory as mem

POLICIES = ("filtered", "full", "joint")
SOURCE = "9f48f19188c7068f8fc482dd733f9bcf242563154c99b8f94c9797695f2bd84b"


def tasks():
    data = (ROOT / "route_memory.json").read_bytes()
    if sha256(data).hexdigest() != SOURCE:
        raise ValueError("memory archive")
    notes = json.loads(data)["notes"]
    groups = []
    for i, (history, bank) in enumerate(zip(mem.histories(), notes, strict=True)):
        rng = Random("pointer/" + str(i))
        highs = iter(rng.sample(range(551, 890), 9))
        test = []
        for j, (cue, key) in enumerate(
            zip(history["cues"], history["routes"], strict=True)
        ):
            side = rng.randrange(2)
            rows = []
            for name in history["names"]:
                x = next(highs)
                win = side if name == key else (i + j) % 2
                rows.append((name, *(x, 1000 - x)[:: (-1) ** win]))
            rng.shuffle(rows)
            flip = [(n, y, x) if n == key else (n, x, y) for n, x, y in rows]
            test.append(
                [
                    dict(cue=cue, rows=batch, target=key + "_" + "LR"[side ^ v])
                    for v, batch in enumerate((rows, flip))
                ]
            )
        groups.append(
            dict(
                test=test,
                names=history["names"],
                routes=history["routes"],
                notes={a: bank[a]["text"] for a in ARMS},
            )
        )
    return groups


def compare(case, name, filtered):
    lines = [f"{n} {x} {y}" for n, x, y in case["rows"] if not filtered or n == name]
    return "\n".join(
        [
            f"Compare only record {name}.",
            "record L R",
            *lines,
            f"Which sensor has the larger count in record {name}? Answer L or R.",
        ]
    )


def retrieve(g, j, a):
    return "\n".join(
        [
            "Find the record for this cue using your own note.",
            "Note:",
            g["notes"][a],
            "Available records: " + ", ".join(g["names"]),
            "Cue: " + g["test"][j][0]["cue"],
            "Give the record name.",
        ]
    )


def accept(f, b, j, s, w):
    return f >= 10 and f - b >= 3 and all(f - v >= 4 for v in (j, s, w))


def summarize(groups, lookups, choices, n):
    rows = []
    for g, lookup, acts in zip(groups, lookups, choices, strict=True):
        r = {}
        for a in ARMS:
            entry = {k: mem.score(g, acts[a][k]) for k in POLICIES}
            entry["ceiling"] = sum(
                x == y for x, y in zip(g["routes"], lookup[a], strict=True)
            )
            r[a] = entry
        rows.append(r)
    totals = {}
    for a in ARMS:
        totals[a] = {
            k: {metric: sum(r[a][k][metric] for r in rows) for metric in rows[0][a][k]}
            for k in POLICIES
        }
        totals[a]["ceiling"] = sum(r[a]["ceiling"] for r in rows)
    effects = {}
    for a, k in (
        ("peer", "full"),
        ("peer", "joint"),
        ("solo", "filtered"),
        ("wrong", "filtered"),
    ):
        ds = [r["peer"]["filtered"]["pairs"] - r[a][k]["pairs"] for r in rows]
        effects[a + "_" + k] = [
            sum(v > 0 for v in ds),
            sum(v < 0 for v in ds),
            ds.count(0),
        ]
    p = totals["peer"]
    passed = accept(
        *(p[k]["pairs"] for k in POLICIES),
        totals["solo"]["filtered"]["pairs"],
        totals["wrong"]["filtered"]["pairs"],
    )
    return dict(
        passed=passed if 20 * n <= 756 else None, missing=n, **totals, wlt=effects
    ), rows


def run(ask):
    groups = tasks()
    pointers = [{} for _ in groups]
    choices = [{} for _ in groups]
    invalid = 0
    for i, g, a in mem.schedule(groups):
        pointers[i][a] = []
        for j in range(3):
            v = ask("lookup", retrieve(g, j, a), sorted(g["names"]))
            valid = v in g["names"]
            invalid += not valid
            pointers[i][a].append(v if valid else "")
    for i, g, a in mem.schedule(groups):
        results = {k: [] for k in POLICIES}
        menu = sorted(n + "_" + s for n in g["names"] for s in "LR")
        for j, pair in enumerate(g["test"]):
            picked = pointers[i][a][j]
            name = picked or g["names"][0]
            for t, x in enumerate(pair):
                rot = (i + ARMS.index(a) + j + t) % 3
                for k in POLICIES[rot:] + POLICIES[:rot]:
                    if k == "joint":
                        v = ask(k, mem.query(x, g["notes"][a]), menu)
                        valid = v in menu
                        action = v
                    else:
                        v = ask(k, compare(x, name, k == "filtered"), ["L", "R"])
                        valid = v in ("L", "R")
                        action = name + "_" + v if picked and valid else ""
                    invalid += not valid
                    results[k].append(action if valid else "")
        choices[i][a] = results
    summary, rows = summarize(groups, pointers, choices, invalid)
    return dict(
        summary=summary, scores=rows, addresses=pointers, actions=choices, tasks=groups
    )


def render(live=False):
    return replay("pointer_use", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
