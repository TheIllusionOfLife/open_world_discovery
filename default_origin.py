"""Recover a global default from matched private or distributed observations."""

import csv
import json
from random import Random
from statistics import mean
from collections import defaultdict, Counter
from hashlib import sha256
from last_contact import DATA, ROOT as ROOT


def load():
    if (
        sha256(DATA.read_bytes()).hexdigest()
        != "08fad6e83d65293d885ff143c1a05b78ec0f423969cb9cc1cde46e0537fef4fb"
    ):
        raise ValueError("contact archive changed")
    t = defaultdict(dict)
    for r in csv.DictReader(DATA.read_text().splitlines()):
        t[r["month"]][r["station"]] = r["windows"].split()
    return [dict(sorted(t[k].items())) for k in sorted(t)]


def common(v):
    return [t for m in v[:13] for t in zip(*m.values(), strict=True) if "-" not in t]


def design(rng, n, i):
    ts = rng.sample(range(n), 22)
    peers = [j for j in range(12) if j != i] * 2
    rng.shuffle(peers)
    return ts, peers, rng.sample(range(1, 5), 4)


def pick(rows, k, order):
    return max(order, key=lambda a: sum(x[a] == x[k] for x in rows))


def trial(pool, i, k, rng):
    ts, peers, order = design(rng, len(pool), i)
    return tuple(
        pick([pool[t][j] for t, j in zip(ts, who, strict=True)], k, order)
        for who in ([i] * 22, peers, [peers[0]] * 22)
    )


def decision(change, co, gain, vsone):
    if change < 0.05:
        return None
    return co >= 0.02 and gain >= 0.002 and vsone > 0


def values(rows, k):
    return [sum(x[a] == x[k] for x in rows) / len(rows) for a in range(1, 5)]


def forecast(months, policies):
    out = []
    for m in months:
        results = {}
        for (s, k), arms in policies.items():
            rows = [x for x in m[s] if x != "-"]
            if rows:
                v = values(rows, k)
                results[s + str(k)] = {
                    a: sum(x * y for x, y in zip(v, p, strict=True))
                    for a, p in arms.items()
                }
        out.append(results)
    return out


def average(out, omit="", k=""):
    return {
        a: mean(
            mean(
                row[a]
                for key, row in block.items()
                if key[:-1] != omit and key.endswith(str(k))
            )
            for block in out
            if block
        )
        for a in next(row for b in out for row in b.values())
    }


def choices(ledger, sl):
    arms = {}
    for key, seq in ledger.items():
        arms[key] = {}
        for name, picks in zip(
            ("private", "distributed", "single"), zip(*seq[sl]), strict=True
        ):
            arms[key][name] = [picks.count(a) / len(picks) for a in range(1, 5)]
    return arms


def delta(scores):
    return scores["distributed"] - scores["private"]


def run():
    v = load()
    pool = common(v)
    if len(pool) < 22:
        return dict(summary=dict(passed=None))
    rng = Random(42607)
    keys = [(s, k) for s in v[0] for k in (5, 6)]
    seq = {key: [] for key in keys}
    for _ in range(512):
        for i, key in enumerate(keys):
            seq[key].append(trial(pool, i // 2, key[1], rng))
    pol = choices(seq, slice(None))
    sizes = []
    for (s, k), group in pol.items():
        rows = [x for m in v[:13] for x in m[s] if x != "-"]
        sizes.append(len(rows))
        hits = values(rows, k)
        group.update(
            co=[0, 0, 0, 1],
            uniform=[0.25] * 4,
            full=[(x == max(hits)) / hits.count(max(hits)) for x in hits],
        )
    out = forecast(v[13:], pol)
    if set().union(*out) != {s + str(k) for s, k in keys}:
        return dict(summary=dict(passed=None))
    acc = average(out)

    def recovery(k=None):
        return {
            a: mean(g[a][-1] for (_, t), g in pol.items() if k is None or k == t)
            for a in acc
        }

    rec = recovery()
    change = mean(a != b for group in seq.values() for a, b, c in group)
    batches = []
    for i in range(0, 512, 64):
        g = choices(seq, slice(i, i + 64))
        batches.append(
            [
                delta(average(forecast(v[13:], g))),
                mean(x["distributed"][3] - x["private"][3] for x in g.values()),
            ]
        )
    sites = [delta(average(out, s)) for s in v[0]]
    months = [delta(average(out[:i] + out[i + 1 :])) for i in range(len(out))]
    passed = decision(
        change, delta(rec), delta(acc), acc["distributed"] - acc["single"]
    )
    summary = dict(
        passed=passed,
        accuracy=acc,
        recovery=rec,
        change=change,
        early=len(pool),
        full=sum(sizes),
        cells=sum(map(len, out)),
        leave_site=[min(sites), max(sites)],
        leave_month=[min(months), max(months)],
        batches=batches,
    )
    cells = [
        dict(
            site=s,
            k=k,
            probs=pol[s, k],
            choices=dict(Counter("".join(map(str, x)) for x in seq[s, k])),
        )
        for s, k in keys
    ]
    return dict(
        summary=summary,
        targets=[(average(out, k=k), recovery(k)) for k in (5, 6)],
        cells=cells,
        months=out,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
