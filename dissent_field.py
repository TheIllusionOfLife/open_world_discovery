import json
from functools import cache
from math import dist
from random import Random
from statistics import pstdev
from probe_design import avg
from shake_plateau import ROOT

DEV = ("auto", "wine", "concrete")
FINAL = ("air", "yacht")
COLS = ("far", "cover", "spread", "turn")


def group(k, x):
    if k == "air":
        return x[1:-1]
    if k == "concrete":
        return tuple(round(a, 1) for a in x[:-2])
    return x[:-2] if k == "yacht" else x[:-1]


@cache
def split(k):
    if k == "concrete":
        lines = (ROOT / "shake_concrete.csv").read_text().splitlines()[1:]
    else:
        name = "lens" if k in DEV else "pulse"
        lines = (ROOT / f"{name}_{k}.txt").read_text().splitlines()
    rows = [tuple(map(float, x.replace(",", " ").split())) for x in lines]
    keys = sorted({group(k, x) for x in rows})
    Random("dissent/" + k).shuffle(keys)
    lookup = {g: (0 if i >= len(keys) // 2 else 1 + i % 4) for i, g in enumerate(keys)}
    parts = [[] for _ in range(5)]
    for x in rows:
        parts[lookup[group(k, x)]].append(x)
    return parts


@cache
def coords(k, part):
    bounds = [(min(v), max(v) - min(v)) for v in zip(*split(k)[0])][:-1]
    return [
        tuple((a - b) / (c or 1) for a, (b, c) in zip(x[:-1], bounds, strict=True))
        for x in split(k)[part]
    ]


def near(ds, ids, n):
    return sorted(ids, key=lambda j: (ds[j], j))[:n]


@cache
def ds(k, part):
    return [[dist(x, y) for y in coords(k, 0)] for x in coords(k, part)]


def draw(k, part, i):
    ids = Random(f"buy/{k}/{part}/{i}").sample(range(len(split(k)[0])), 21)
    base = ids[:12]
    batches = [ids[j : j + 3] for j in range(12, 21, 3)]
    src = split(k)[0]
    prior = [near(v, base, 3) for v in ds(k, part)]
    options = []
    for b in batches:
        spread = []
        far = []
        for j in b:
            v = ds(k, 0)[j]
            top = near(v, base, 3)
            spread.append(pstdev(src[t][-1] for t in top))
            far.append(v[top[0]])
        cover = []
        turn = []
        for v, t in zip(ds(k, part), prior, strict=True):
            new = min((v[h], h) for h in b)
            cover.append(max(0, v[t[0]] - new[0]))
            turn.append(int(new < (v[t[2]], t[2])))
        options.append([avg(far), avg(cover), avg(spread), avg(turn)])
    return dict(k=k, part=part, i=i, base=base, batches=batches, options=options)


def errors(d, ns=(3,)):
    k, p = d["k"], d["part"]
    src = split(k)[0]
    v = {n: [] for n in ns}
    for b in [[], *d["batches"]]:
        totals = dict.fromkeys(ns, 0.0)
        for a, x in zip(ds(k, p), split(k)[p], strict=True):
            top = near(a, d["base"] + b, max(ns))
            for n in ns:
                totals[n] += abs(x[-1] - sum(src[j][-1] for j in top[:n]) / n)
        for n in ns:
            v[n].append(totals[n])
    return {str(n): [round(100 * t / vs[0], 6) for t in vs[1:]] for n, vs in v.items()}


def pick(opts, j):
    return max(range(3), key=lambda a: opts[a][j])


def compare(e, opts):
    return dict(uniform=avg(e), oracle=min(e), keep=100) | {
        a: e[pick(opts, j)] for j, a in enumerate(COLS)
    }


def trial(k, p, i):
    d = draw(k, p, i)
    e = errors(d, (1, 3, 5))
    return d | dict(errors=e, loss={n: compare(v, d["options"]) for n, v in e.items()})


def summarize(rows):
    return {
        n: {
            a: dict(
                mean=avg(r["loss"][n][a] for r in rows),
                harm=sum(r["loss"][n][a] > 100 for r in rows),
            )
            for a in rows[0]["loss"][n]
        }
        for n in rows[0]["loss"]
    }


def run():
    rows = {k: [trial(k, p, i) for p in range(1, 5) for i in range(24)] for k in DEV}
    return dict(metrics={k: summarize(v) for k, v in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
