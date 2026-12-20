from functools import cache
from dissent_clash import read
from relay import main
import re
import json
from itertools import product
from random import Random
from statistics import pstdev
from dissent_ballot import codebook, decision, options, pick, RULES, avg
from dissent_field import FINAL, ds, near, split, ROOT
from probe_synthesis import audit

PATHS = list(product(range(3), repeat=3))
PRIOR = "clash onsite route ring retest layout meter neighbors recipe scout incident handoff ballot".split()


def ledger(s):
    counts = {}
    for a in PRIOR:
        stream = list(
            map(json.loads, (ROOT / f"dissent_{a}.jsonl").read_text().splitlines())
        )
        counts[a] = audit(stream, json.loads((ROOT / f"dissent_{a}.json").read_text()))
    counts["crossing"] = dict(calls=len(s.keys), tokens=s.cost)
    return dict(
        calls=sum(t["calls"] for t in counts.values()),
        tokens=list(
            map(sum, zip(*(t["tokens"] for t in counts.values()), strict=True))
        ),
        streams=counts,
    )


def scrub(text):
    return re.sub(r"Choose [ABC] ", "", text)


def rotate(b):
    return dict(A=b["B"], B=b["C"], C=b["A"])


def transfer(s, r, winner):
    i = r["i"]
    old = codebook(i)
    current = rotate(old)
    note = r["note"]
    policies = r["choices"] | dict(train=winner, random="uniform")
    prompts = dict(
        empty="", memo=note, clean=scrub(note), meaning=RULES[r["choices"]["both"]]
    )
    return dict(
        i=i,
        old=old,
        current=current,
        note=note,
        clean=prompts["clean"],
        choices=policies
        | {a: decision(s, f"{i}/{a}", current, n) for a, n in prompts.items()},
    )


def schedule(k, p, i):
    ids = Random(f"crossing/{k}/{p}/{i}").sample(range(len(split(k)[0])), 39)
    return dict(
        k=k,
        p=p,
        i=i,
        base=ids[:12],
        stages=[[ids[j : j + 3] for j in range(a, a + 9, 3)] for a in (12, 21, 30)],
    )


@cache
def rounded(k, p):
    return [[round(v, 12) for v in row] for row in ds(k, p)]


def refresh(t, base, bs, distance=ds):
    k, p = t["k"], t["p"]
    src = split(k)[0]
    target = distance(k, p)
    old = [min(d[h] for h in base) for d in target]

    def describe(b):
        spread = avg(
            pstdev(src[j][-1] for j in near(distance(k, 0)[h], base, 3)) for h in b
        )
        cover = avg(
            max(0, z - min(d[j] for j in b)) for z, d in zip(old, target, strict=True)
        )
        return [None, cover, spread]

    return dict(k=k, base=base, batches=bs, options=[describe(b) for b in bs])


def follow(t, a, distance=ds):
    base = t["base"]
    path = []
    for bs in t["stages"]:
        opts = options(refresh(t, base, bs, distance), distance)
        j = pick(opts, list(RULES).index(a))
        path.append(j)
        base = base + bs[j]
    return tuple(path)


def evaluate(t, distance=ds):
    k, p = t["k"], t["p"]
    routes = {a: follow(t, a, distance) for a in RULES}
    src = split(k)[0]

    def errors(path):
        ids = t["base"] + sum((bs[j] for bs, j in zip(t["stages"], path)), [])
        es = dict.fromkeys((1, 3, 5), 0.0)
        for d, x in zip(distance(k, p), split(k)[p], strict=True):
            nn = near(d, ids, 5)
            for n in es:
                es[n] += abs(x[-1] - sum(src[h][-1] for h in nn[:n]) / n)
        return es

    before = errors(())

    def ratios(paths):
        after = {q: errors(q) for q in paths}

        def rel(q, n):
            return 100 * after[q][n] / before[n]

        return {
            str(n): {a: round(rel(q[: len(paths[0])], n), 6) for a, q in routes.items()}
            | dict(
                uniform=avg(rel(q, n) for q in paths),
                best=round(min(rel(q, n) for q in paths), 6),
            )
            for n in before
        }

    return t | dict(
        routes=routes, first=ratios([(0,), (1,), (2,)]), final=ratios(PATHS)
    )


def summary(rs, records, when="final", n="3"):
    vals = {a: avg(t[when][n][a] for t in rs) for a in rs[0][when][n]}
    return dict(
        policies=vals,
        deploy={
            a: avg(vals[r["choices"][a]] for r in records)
            for a in records[0]["choices"]
        },
    )


def analyze(rs, records):
    full = summary(rs, records)
    v = full["deploy"]
    return dict(
        first=summary(rs, records, "first"),
        final=full,
        passed=all(v[a] - v["both"] >= 1 for a in ("solo", "random", "train")),
        sensitivity={n: summary(rs, records, n=n) for n in ("1", "5")},
        omit={
            str(p): summary([t for t in rs if t["p"] != p], records)
            for p in range(1, 5)
        },
    )


def sensitivity(rows, records):
    other = [evaluate(t, rounded) for t in rows]
    changed = {
        key: sum(t[key]["3"] != r[key]["3"] for t, r in zip(rows, other, strict=True))
        for key in ("first", "final")
    }
    return dict(changed=changed, metrics=analyze(other, records))


def run(s):
    prior = read("ballot")
    records = [transfer(s, r, prior["winner"]) for r in prior["records"]]
    rows = {
        k: [evaluate(schedule(k, p, i)) for p in range(1, 5) for i in range(24)]
        for k in FINAL
    }
    return dict(
        usage=ledger(s),
        rounded_distances={k: sensitivity(rs, records) for k, rs in rows.items()},
        records=records,
        metrics={k: analyze(rs, records) for k, rs in rows.items()},
        rows=rows,
    )


if __name__ == "__main__":
    main(run)
