"""Can a single marked example help with the other two cues after withdrawal?"""

from itertools import permutations
from random import Random
import sys
from pointer_use import retrieve, compare
from route_memory import ROOT as ROOT, replay
import route_memory as mem

VOCAB = (
    ("coral jade pearl", "pinecone ridge dune"),
    ("flute drum horn", "oak elm ash"),
    ("fog rain snow", "pond field road"),
)
ARMS = ("solo", "one", "false", "all")


def generate(i, cues, names, routes, mark, seed):
    rng = Random(seed)
    highs = [iter(rng.sample(range(51, 90), 9)), iter(rng.sample(range(551, 890), 9))]
    train, test = [], []
    for j, (cue, key) in enumerate(zip(cues, routes, strict=True)):
        for t, size in enumerate((100, 1000)):
            side = rng.randrange(2)
            other = (i + j) % 2 if t else 1 - side
            rows = []
            for name in names:
                v = next(highs[t])
                rows.append(
                    (name, *(v, size - v)[:: (-1) ** (side if name == key else other)])
                )
            rng.shuffle(rows)
            x = dict(cue=cue, rows=rows, target=key + "_" + "LR"[side])
            if t == 0:
                train.append(x)
            else:
                alt = [(n, y, v) if n == key else (n, v, y) for n, v, y in rows]
                test.append([x, dict(cue=cue, rows=alt, target=key + "_" + "RL"[side])])
    return dict(
        cues=cues, names=names, routes=routes, mark=mark, train=train, test=test
    )


def groups():
    out = []
    for block, (c, n) in enumerate(VOCAB):
        routes = list(permutations(n.split()))
        Random("anchor/map/" + str(block)).shuffle(routes)
        for assignment in routes:
            i = len(out)
            out.append(
                generate(
                    i, c.split(), n.split(), assignment, block, "anchor/case/" + str(i)
                )
            )
    return out


def practice(g, a):
    if a in ("solo", "all"):
        return mem.practice(g, "solo" if a == "solo" else "peer")
    source = mem.practice(g, "peer" if a == "one" else "wrong")
    lines = []
    j = 0
    for line in source.splitlines():
        if line.startswith("Supporting record"):
            j += 1
            if j != g["mark"] + 1:
                continue
        lines.append(line)
    return "\n".join(lines)


def accept(address, pairs, solo, false, gains):
    return (
        address >= 26
        and pairs >= 19
        and min(pairs - solo, pairs - false) >= 4
        and sum(v > 0 for v in gains) >= 2
    )


def schedule(data):
    for i, g in enumerate(data):
        j = i % 4
        for a in ARMS[j:] + ARMS[:j]:
            yield i, g, a


def scored(g, s):
    values = {}
    for j, (route, pair) in enumerate(zip(g["routes"], g["test"], strict=True)):
        prefix = "marked_" if j == g["mark"] else ""
        correct = s["addresses"][j] == route
        hits = sum(
            correct and x["target"][-1] == v
            for x, v in zip(pair, s["sensors"][j], strict=True)
        )
        for key, z in dict(
            mapped=s["parsed"][j] == route, address=correct, hits=hits, pairs=hits == 2
        ).items():
            k = prefix + key
            values[k] = values.get(k, 0) + z
    return values


def run(ask):
    data = groups()
    traces = [{} for _ in data]
    bad_notes = bad_actions = 0
    for i, g, a in schedule(data):
        note = mem.clean(ask(a, practice(g, a), None))
        bad_notes += not note
        traces[i][a] = dict(
            note=note, parsed=mem.parse(note, g), addresses=[], sensors=[]
        )
    for i, g, a in schedule(data):
        trace = traces[i][a]
        for j in range(3):
            p = retrieve(g | {"notes": {a: trace["note"]}}, j, a)
            addr = ask(a, p, sorted(g["names"]))
            bad_actions += addr not in g["names"]
            trace["addresses"].append(addr if addr in g["names"] else "")
    for i, g, a in schedule(data):
        trace = traces[i][a]
        for j, pair in enumerate(g["test"]):
            name = trace["addresses"][j] or g["names"][0]
            values = []
            for x in pair:
                r = ask(a, compare(x, name, True), ["L", "R"])
                values.append(r)
                bad_actions += r not in ("L", "R")
            trace["sensors"].append(values)
    rows = [
        {a: scored(g, s[a]) for a in ARMS} for g, s in zip(data, traces, strict=True)
    ]

    def total(part, a):
        return {k: sum(r[a][k] for r in part) for k in part[0][a]}

    totals = {a: total(rows, a) for a in ARMS}
    blocks = [{a: total(rows[i : i + 6], a)["pairs"] for a in ARMS} for i in (0, 6, 12)]
    wlt = {}
    for a in ("solo", "false", "all"):
        ds = [r["one"]["pairs"] - r[a]["pairs"] for r in rows]
        wlt[a] = [sum(x > 0 for x in ds), sum(x < 0 for x in ds), ds.count(0)]
    winner = totals["one"]
    passed = accept(
        winner["address"],
        winner["pairs"],
        totals["solo"]["pairs"],
        totals["false"]["pairs"],
        [b["one"] - b["solo"] for b in blocks],
    )
    return dict(
        summary=dict(
            passed=passed if bad_notes <= 3 and bad_actions <= 32 else None,
            bad_notes=bad_notes,
            bad_actions=bad_actions,
            **totals,
            blocks=blocks,
            wlt=wlt,
        ),
        scores=rows,
        traces=traces,
        histories=data,
    )


def render(live=False):
    return replay("single_anchor", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
