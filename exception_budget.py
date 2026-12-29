"""Allocate validation to recipients of dissenting recommendations."""

from statistics import mean
from math import comb
from itertools import combinations
import json
from peer_sync import ROOT as ROOT, load, hits, choose


def counts(rows):
    ds = [x for x in rows if "-" not in x and x[0] != x[1]]
    return sum(x[1] == x[2] for x in ds), len(ds)


def majority(w, n, k=15):
    if n < k or k % 2 == 0 or not 0 <= w <= n:
        raise ValueError("invalid vote")
    return sum(
        comb(w, r) * comb(n - w, k - r) for r in range(k // 2 + 1, k + 1)
    ) / comb(n, k)


def arms(copy, pool, p):
    d = copy != pool
    return dict(
        copy=copy,
        pool=pool,
        target=p if d else pool,
        uniform=pool + (p - pool) * 7 / 12,
        reverse=pool + (p - pool) * 2 / 7 if d else p,
        all=p,
    )


def accept(g, r):
    return (
        g["uniform"] >= 0.001
        and min(g["reverse"], g["pool"], g["copy"]) > 0
        and r <= 0.2
    )


def worth(v, s):
    blocks = [hits(m[s]) for m in v]
    return [mean(t[j] / t[2] for t in blocks if t[2]) for j in (0, 1)]


def run():
    v = load()
    early = {s: [x for m in v[:13] for x in m[s]] for s in v[0]}
    rows = []
    for s in early:
        h = choose(early, s)["actions"]
        val = [x for m in v[13:19] for x in m[s]]
        w, n = counts(val)
        if n < 15 or not any(hits(m[s])[2] for m in v[19:]):
            return dict(summary=dict(passed=None))
        p = majority(w, n)
        q = arms(h["near"], h["pool"], p)
        co, ozone = worth(v[19:], s)
        scores = {a: co + f * (ozone - co) for a, f in q.items()}
        rows.append(
            dict(
                site=s,
                screen=sum("-" not in x[:2] for x in val),
                votes=[w, n],
                dissent=q["copy"] != q["pool"],
                actions=q,
                scores=scores,
                co=co,
                ozone=ozone,
            )
        )
    dissent = [r for r in rows if r["dissent"]]
    if len(dissent) != 7:
        return dict(summary=dict(passed=None))
    acc = {a: mean(r["scores"][a] for r in rows) for a in q}
    g = {a: acc["target"] - x for a, x in acc.items()}
    subset = [
        acc["pool"] + sum(xs) / 12
        for xs in combinations(
            [r["scores"]["all"] - r["scores"]["pool"] for r in rows], 7
        )
    ]
    rank = sum(x >= acc["target"] - 1e-12 for x in subset)
    changed = [r["scores"]["target"] - r["scores"]["copy"] for r in rows]
    leave = {}
    for a in acc:
        ds = [r["scores"]["target"] - r["scores"][a] for r in rows]
        leave[a] = [(sum(ds) - x) / 11 for x in (max(ds), min(ds))]
    coverage = [sum(r["screen"] for r in group) for group in (dissent, rows)]
    result = dict(
        passed=accept(g, rank / len(subset)),
        accuracy=acc,
        gains=g,
        rank=rank,
        best=max(subset),
        correction=sum(max(x, 0) for x in changed) / 12,
        harm=sum(min(x, 0) for x in changed) / 12,
        screen=coverage,
        labels=sum(r["votes"][1] for r in rows),
        leave=leave,
    )
    return dict(summary=result, sites=rows)


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
