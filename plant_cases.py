"""Selective reuse of an archived measurement recommendation on real panels."""

from collections import defaultdict
from functools import cache
from hashlib import sha256
import json
from math import dist
from random import Random
from statistics import mean, pstdev
import sys

from forge_author import ROOT, choices, read, scale
from forge_transfer import FREEZE, nearest, split

POWER = "b1cb16034e0b46df3ef03362a15ec78ccc39f0604539db6b26fc5319d6c9f471"
BATCHES = [list(range(i, i + 3)) for i in (12, 15, 18)]
BASE = list(range(12))
TEST = range(21, 45)


@cache
def panels():
    path = ROOT / "forge_power.txt"
    if sha256(path.read_bytes()).hexdigest() != POWER:
        raise ValueError("power archive changed")
    used = {r[:-1] for group in split("power") for r in group}
    groups = defaultdict(list)
    for line in path.read_text().splitlines():
        *x, y = map(float, line.split())
        if tuple(x) not in used:
            groups[tuple(x)].append(y)
    ids = sorted(groups)
    if len(ids) != 8327:
        raise ValueError("key count")
    Random("horizon/power").shuffle(ids)
    return [
        [(*x, mean(groups[x])) for x in ids[i : i + 45]] for i in range(0, 8280, 45)
    ]


@cache
def formula():
    if sha256((ROOT / "forge_freeze.json").read_bytes()).hexdigest() != FREEZE:
        raise ValueError("policy archive changed")
    return read("freeze")["records"][1]["policies"]["real"]


def distances(rows):
    cols = list(zip(*(r[:-1] for r in rows[:21]), strict=True))
    spans = [(min(c), max(c) - min(c) or 1) for c in cols]
    z = [[(x - lo) / w for x, (lo, w) in zip(r[:-1], spans, strict=True)] for r in rows]
    return [[round(dist(x, t), 12) for t in z[:21]] for x in z]


def describe(rows):
    d = distances(rows)
    old = [nearest(row, BASE) for row in d]

    def features(batch):
        after = [nearest(d[i], BASE + batch) for i in TEST]
        return [
            mean(d[i][old[i][0]] for i in batch),
            mean(
                d[i][old[i][0]] - d[i][ns[0]] for i, ns in zip(TEST, after, strict=True)
            ),
            mean(pstdev(rows[j][-1] for j in old[i]) for i in batch),
            mean(old[i] != ns for i, ns in zip(TEST, after, strict=True)),
        ]

    x = scale([features(b) for b in BATCHES])
    a, b = [choices(e, dict(x=x))[0] for e in ("C", formula())]
    delta = [u - v for u, v in zip(x[b], x[a], strict=True)]
    return dict(a=a, b=b, x=x, delta=delta)


def losses(rows):
    d = distances(rows)

    def mae(batch):
        return mean(
            abs(rows[i][-1] - mean(rows[j][-1] for j in nearest(d[i], BASE + batch)))
            for i in TEST
        )

    initial = mae([])
    if not initial:
        raise ValueError("zero pre-acquisition loss")
    return [100 * mae(b) / initial for b in BATCHES]


def observe(rows):
    plan = describe(rows)
    loss = losses(rows)
    return dict(**plan, loss=loss, gain=loss[plan["a"]] - loss[plan["b"]])


def neighbors(item, source):
    if item["a"] == item["b"]:
        return []
    candidates = [j for j, r in enumerate(source) if r["a"] != r["b"]]
    return sorted(
        candidates, key=lambda j: (dist(item["delta"], source[j]["delta"]), j)
    )[:5]


def accept(gains, ids):
    return bool(ids) and mean(gains[j] for j in ids) > 0


def choose(item, source):
    ids = neighbors(item, source)
    yes = None if item["a"] == item["b"] else accept([r["gain"] for r in source], ids)
    return dict(**item, peers=ids, accept=yes, selected=item["b"] if yes else item["a"])


def contrasts(pairs):
    # Sums of peer advantages over accepted and rejected opportunities.
    n = len(pairs)
    count = sum(y is not None for _, y in pairs)
    take = sum(d for d, y in pairs if y)
    all_gain = sum(d for d, _ in pairs)
    rate = sum(bool(y) for _, y in pairs) / (count or 1)
    return [take / n, (take - all_gain) / n, (take - rate * all_gain) / n]


def constrained(gains, n):
    if len(gains) < 10:
        return None
    best = sorted(gains, reverse=True)
    return max(sum(best[:i]) / n for i in range(5, len(gains) - 4))


def passed(gains, yes, no):
    return min(gains) >= 0.25 and min(yes, no) >= 5


def summarize(trials):
    pairs = [(r["gain"], r["accept"]) for r in trials]
    take = [g for g, y in pairs if y]
    skip = [g for g, y in pairs if y is False]
    gains = contrasts(pairs)
    losses = {k: mean(r["loss"][r[k]] for r in trials) for k in ("a", "b", "selected")}

    def stats(v):
        return dict(
            n=len(v),
            wins=sum(d > 0 for d in v),
            losses=sum(d < 0 for d in v),
            mean=mean(v) if v else None,
            benefit=sum(max(d, 0) for d in v),
            damage=sum(max(-d, 0) for d in v),
        )

    return dict(
        gain_vs_A_B_rate=gains,
        accepted=stats(take),
        declined=stats(skip),
        agreement=len(pairs) - len(take) - len(skip),
        loss=losses,
        rate_loss=losses["selected"] + gains[2],
        random=mean(mean(r["loss"]) for r in trials),
        oracle=mean(min(r["loss"]) for r in trials),
        oracle_AB=mean(min(r["loss"][r["a"]], r["loss"][r["b"]]) for r in trials),
        constrained_gain_A=constrained(take + skip, len(pairs)),
        passed=passed(gains, len(take), len(skip)),
    )


def intervals(pairs, seed=38101):
    rng = Random(seed)
    samples = [contrasts(rng.choices(pairs, k=len(pairs))) for _ in range(5000)]
    return [[sorted(c)[124], sorted(c)[4874]] for c in zip(*samples, strict=True)]


def permuted(source, trials):
    rng = Random(38102)
    idx = [j for j, r in enumerate(source) if r["a"] != r["b"]]
    gains = [r["gain"] for r in source]
    results = []
    for _ in range(256):
        shuffled = gains.copy()
        for j, k in zip(idx, rng.sample(idx, len(idx)), strict=True):
            shuffled[j] = gains[k]
        results.append(
            sum(r["gain"] for r in trials if accept(shuffled, r["peers"])) / len(trials)
        )
    return dict(mean=mean(results), range=[min(results), max(results)], draws=results)


def run(development=False):
    blocks = panels()
    source = [observe(b) for b in blocks[8:64]]

    def apply(rows):
        # Commit all switches from visible inputs before reading any alternative losses.
        plans = [choose(describe(r), source) for r in rows]
        out = []
        for p, r in zip(plans, rows, strict=True):
            es = losses(r)
            out.append(dict(**p, loss=es, gain=es[p["a"]] - es[p["b"]]))
        return out

    dev = apply(blocks[:8])
    if development:
        return dict(summary=summarize(dev), trials=dev)
    held = apply(blocks[64:])
    fixed = "b" if sum(r["gain"] for r in source) > 0 else "a"
    return dict(
        summary=summarize(held),
        intervals=intervals([(r["gain"], r["accept"]) for r in held]),
        formula=formula(),
        fixed=fixed,
        source_disagreements=sum(r["a"] != r["b"] for r in source),
        source_permutation=permuted(source, held),
        development=dev,
        source=source,
        held=held,
    )


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1:] == ["--dev"]), indent=2))
