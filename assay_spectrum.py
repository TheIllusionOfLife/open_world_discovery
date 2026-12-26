"""Transfer a learned spectral offset to an untrained frequency."""

from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
import json
from random import Random
from statistics import median, mean
from pulse_domains import parts, group

GRID = (630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300)
GOALS = (2, 5, 8)
OFFSETS = (-2, -1, 1, 2)
A = range(4)


@cache
def spectra():
    result = defaultdict(dict)
    for part in parts(0):
        for r in part:
            block = result[group(0, r)]
            if r[0] in block:
                raise ValueError("duplicate frequency")
            block[r[0]] = r[-1]
    return result


def profiles():
    d = spectra()
    keys = sorted(d, key=lambda k: sha256(("spectra-v1/" + str(k)).encode()).digest())
    return [tuple(d[k][j] for j in GRID) for k in keys if set(GRID) <= d[k].keys()]


def split():
    data = profiles()
    cuts = list(map(median, zip(*data[:16])))
    bits = [tuple(v >= c for v, c in zip(r, cuts, strict=True)) for r in data]
    return bits[:16], bits[16:32], bits[32:56], bits[56:]


def score(rows, t, a):
    return mean(r[t] == r[t + OFFSETS[a]] for r in rows)


def mentor(peer, t):
    return {j: max(A, key=lambda a: score(peer, j, a)) for j in GOALS if j != t}


def trial(peer, train, t, seed):
    tips = mentor(peer, t)
    rng = Random(f"offset/{t}/{seed}")
    log = defaultdict(list)
    for i, row in enumerate(train):
        for j, (target, tip) in enumerate(tips.items()):
            random = rng.randrange(4)
            for arm, shift in [
                ("solo", None),
                ("guided", 0),
                ("shift1", 1),
                ("shift2", 2),
                ("shift3", 3),
            ]:
                a = random if shift is None or (i + j) % 2 else (tip + shift) % 4
                log[arm].append((a, row[target] == row[target + OFFSETS[a]]))
    return log


def greedy(log):
    n = Counter(a for a, y in log)
    k = Counter(a for a, y in log if y)
    return max(A, key=lambda a: (1 + k[a]) / (2 + n[a]))


def policies(peer, train, t, seed):
    return {arm: greedy(log) for arm, log in trial(peer, train, t, seed).items()}


def evaluate(peer, train, held, t):
    tips = mentor(peer, t)
    counts = Counter(tips.values())
    mode = max(A, key=lambda a: counts[a])
    fixed = [score(held, t, a) for a in A]
    dist = defaultdict(Counter)
    batches = []
    for b in range(6):
        runs = [policies(peer, train[b * 4 : b * 4 + 4], t, (b, i)) for i in range(64)]
        outcomes = {}
        for arm in runs[0]:
            dist[arm].update(p[arm] for p in runs)
            outcomes[arm] = mean(fixed[p[arm]] for p in runs)
        outcomes["scrambled"] = mean(outcomes["shift" + str(i)] for i in range(1, 4))
        batches.append(outcomes)
    acc = {k: mean(r[k] for r in batches) for k in batches[0]}
    diffs = {k: [r["guided"] - r[k] for r in batches] for k in ("solo", "scrambled")}
    seen = {g + d for g in tips for d in OFFSETS}
    return dict(
        accuracy=acc,
        teacher={GRID[g]: OFFSETS[a] for g, a in tips.items()},
        mode=fixed[mode],
        fixed=fixed,
        ceiling=max(fixed),
        shared_probes=[GRID[t + d] for d in OFFSETS if t + d in seen],
        choice_counts=dist,
        paired_ranges={k: [min(v), max(v)] for k, v in diffs.items()},
        batches=batches,
    )


def run():
    ref, peer, train, held = split()
    results = {GRID[t]: evaluate(peer, train, held, t) for t in GOALS}
    acc = [r["accuracy"] for r in results.values()]
    d = {k: mean(a["guided"] - a[k] for a in acc) for k in ("solo", "scrambled")}
    wins = sum(a["guided"] > max(a["solo"], a["scrambled"]) for a in acc)
    guided = mean(a["guided"] for a in acc)
    lower, upper = [mean(r["fixed"][i] for r in results.values()) for i in (1, 2)]
    ok = (
        min(d.values()) >= 0.01
        and wins >= 2
        and guided > lower
        and guided >= (lower + upper) / 2
    )
    return dict(
        outcome="positive" if ok else "negative",
        guided=guided,
        gains=d,
        wins=wins,
        lower=lower,
        upper=upper,
        sizes=list(map(len, [ref, peer, train, held])),
        missing_by_reason=dict(
            incomplete_spectra=len(spectra()) - len(profiles()), invalid_action=0
        ),
        targets=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
