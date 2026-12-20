import json
from collections import defaultdict
from functools import cache
from hashlib import sha256
from math import dist, isfinite
from random import Random
from statistics import pstdev
from forge_author import scale, choices, read, avg, ROOT
from probe_synthesis import audit

STREAMS = "author witness plateau patch bench omit experiment challenge rival repair switch offset freeze".split()
FREEZE = "27897632d7fb561fe011cbd845e60dba4dcc19e70d5472f655733c36a049673b"
CONTROLS = ("initial", "reverse", "cover", "shuffled")


def usage():
    counts = {}
    for a in STREAMS:
        rows = list(
            map(json.loads, (ROOT / f"forge_{a}.jsonl").read_text().splitlines())
        )
        counts[a] = audit(rows, json.loads((ROOT / f"forge_{a}.json").read_text()))
    return dict(
        calls=sum(t["calls"] for t in counts.values()),
        tokens=list(
            map(sum, zip(*(t["tokens"] for t in counts.values()), strict=True))
        ),
        streams=counts,
    )


def project(k, row):
    n = {"heat": 9, "power": 5}[k]
    x = tuple(row[:n])
    if len(x) != n or not all(isinstance(a, (int, float)) and isfinite(a) for a in x):
        raise ValueError("incomplete observation")
    return x


def key(k, r):
    return r[:5] if k == "heat" else r[:-1]


@cache
def split(k):
    g = defaultdict(list)
    for line in (ROOT / f"forge_{k}.txt").read_text().splitlines():
        r = project(k, tuple(map(float, line.split())))
        g[key(k, r)].append(r)
    ids = sorted(g)
    Random("forge/transfer/" + k).shuffle(ids)
    if k == "heat":
        if len(ids) != 12:
            raise ValueError("shape count")
        return [sum((g[h] for h in ids[:6]), [])] + [g[h] for h in ids[6:]]
    return [[g[h][0] for h in ids[:600]]] + [
        [g[h][0] for h in ids[j : j + 100]] for j in range(600, 1200, 100)
    ]


@cache
def distances(k, p):
    src = split(k)[0]
    bounds = [(min(a), max(a) - min(a)) for a in zip(*src)][:-1]

    def scaled(t):
        return tuple(
            (v - lo) / (w or 1) for v, (lo, w) in zip(t[:-1], bounds, strict=True)
        )

    rows = list(map(scaled, src))
    return [[round(dist(v, w), 12) for w in rows] for v in map(scaled, split(k)[p])]


def nearest(d, ids):
    return sorted(ids, key=lambda j: (round(d[j], 12), j))[:3]


def draw(k, p, i):
    src = split(k)[0]
    ids = Random(f"forge/final/{k}/{p}/{i}").sample(range(len(src)), 21)
    base = ids[:12]
    bs = [ids[j : j + 3] for j in (12, 15, 18)]
    target = distances(k, p)
    old = [nearest(v, base) for v in target]

    def desc(b):
        far = []
        spread = []
        for j in b:
            v = distances(k, 0)[j]
            top = nearest(v, base)
            far.append(v[top[0]])
            spread.append(pstdev(src[t][-1] for t in top))
        cover = []
        turn = []
        for v, t in zip(target, old, strict=True):
            new = min((v[h], h) for h in b)
            cover.append(max(0, v[t[0]] - new[0]))
            turn.append(int(new < (v[t[2]], t[2])))
        return list(map(avg, (far, cover, spread, turn)))

    x = scale([desc(b) for b in bs])

    def errors(b):
        sums = [0.0, 0.0, 0.0]
        for v, t in zip(target, split(k)[p], strict=True):
            q = sorted(base + b, key=lambda j: (v[j], j))[:5]
            for pos, n in enumerate((1, 3, 5)):
                sums[pos] += abs(t[-1] - sum(src[j][-1] for j in q[:n]) / n)
        return sums

    before = errors([])
    after = list(map(errors, bs))
    return dict(
        k=k,
        p=p,
        i=i,
        base=base,
        batches=bs,
        x=x,
        errors={
            str(n): [round(100 * r[pos] / before[pos], 6) for r in after]
            for pos, n in enumerate((1, 3, 5))
        },
    )


def passed(d):
    return all(round(d[a] - d["real"], 6) >= 0.5 for a in CONTROLS)


def summary(rs, policies, n):
    def row(r):
        es = r["errors"][n]
        vals = {e: avg(es[j] for j in choices(e, r)) for e in forms}
        return {a: avg(vals[t[a]] for t in policies) for a in policies[0]} | dict(
            oracle=min(es)
        )

    forms = {e for t in policies for e in t.values()}
    rows = list(map(row, rs))
    return {a: avg(t[a] for t in rows) for a in rows[0]}


def assess(rs, policies):
    def error(e, t):
        return avg(t["errors"]["3"][j] for j in choices(e, t))

    diffs = [
        error(ps["initial"], r) - error(ps["real"], r) for ps in policies for r in rs
    ]
    score = summary(rs, policies, "3")
    return dict(
        metrics=score,
        passed=passed(score),
        wins=sum(v > 0 for v in diffs),
        losses=sum(v < 0 for v in diffs),
        ties=diffs.count(0),
        gains=avg(max(v, 0) for v in diffs),
        harm=avg(max(-v, 0) for v in diffs),
        sensitivity={n: summary(rs, policies, n) for n in ("1", "5")},
        omit=[
            summary([r for r in rs if r["p"] != p], policies, "3") for p in range(1, 7)
        ],
    )


def run():
    if sha256((ROOT / "forge_freeze.json").read_bytes()).hexdigest() != FREEZE:
        raise ValueError("archive changed")
    ps = [t["policies"] for t in read("freeze")["records"]]
    rows = {
        k: [draw(k, p, i) for p in range(1, 7) for i in range(32)]
        for k in ("heat", "power")
    }
    return dict(
        usage=usage(),
        metrics={k: assess(rs, ps) for k, rs in rows.items()},
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
