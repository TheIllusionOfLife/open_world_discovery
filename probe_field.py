from random import Random
from functools import cache
from math import dist, log1p
from hashlib import sha256
from statistics import mean, pstdev
from shake_plateau import ROOT
from probe_design import ABC, avg
from probe_goal import parse
from relay import main

DOMAINS = ("cpu", "bike")
HASHES = {
    "cpu": "257d322f5ba65c9ab55f676c44436c84cf16005e433be51e0bf0a0675a8690a2",
    "bike": "00d5e124655acdf50f46617007ec94774cb2b37ca641c4a1a8ba947813be2a31",
}
USER = "I represent future users. Prefer covering more of their settings."
HUNTER = "I investigate unusual cases. I want data far outside our existing samples."


@cache
def split(k):
    src = (ROOT / f"probe_{k}.txt").read_bytes()
    if sha256(src).hexdigest() != HASHES[k]:
        raise ValueError("data mismatch")
    raw = [line.split() for line in src.decode().splitlines()]
    vendors = sorted({r[0] for r in raw})
    Random("vendors").shuffle(vendors)
    parts = [[] for _ in range(4)]
    for group, *values in raw:
        if k == "cpu":
            j = vendors.index(group)
            part = 0 if j >= 15 else 1 + j // 5
            nums = [log1p(float(v)) for v in values]
        else:
            part = 0 if group.startswith("2011") else 1 + (int(group[5:7]) - 1) // 4
            nums = list(map(float, values))
        parts[part].append((group, tuple(nums[:-1]), nums[-1]))
    lo = list(map(min, zip(*(x for _, x, _ in parts[0]))))
    hi = list(map(max, zip(*(x for _, x, _ in parts[0]))))
    return tuple(
        tuple(
            (g, tuple((u - a) / (b - a) for u, a, b in zip(x, lo, hi, strict=True)), y)
            for g, x, y in p
        )
        for p in parts
    )


def mae(pred, y):
    return mean(abs(a - b) for a, b in zip(pred, y, strict=True))


@cache
def distance(k, part):
    src = split(k)[0]
    return [[dist(x, v) for _, v, _ in src] for _, x, _ in split(k)[part]]


def evaluate(k, part, ids):
    src = split(k)[0]
    result = []
    for d in distance(k, part):
        nearest = sorted(ids, key=lambda j: (d[j], j))[:3]
        result.append(sum(src[j][2] for j in nearest) / 3)
    return mae(result, [r[2] for r in split(k)[part]])


def describe(k, part, base, batch):
    src = split(k)[0]
    novelty = []
    spread = []
    for j in batch:
        d = distance(k, 0)[j]
        near = sorted(base, key=lambda a: (d[a], a))[:3]
        novelty.append(d[near[0]])
        spread.append(pstdev(src[a][2] for a in near))
    cover = []
    for d in distance(k, part):
        old = min(d[j] for j in base)
        cover.append(max(0, old - min(d[j] for j in batch)))
    return [avg(novelty), avg(cover), avg(spread)]


def draw(k, i, block):
    sample = Random(f"acquire/{k}/{i}/{block}").sample(range(len(split(k)[0])), 21)
    base = sample[:12]
    batches = [sample[j : j + 3] for j in range(12, 21, 3)]
    return dict(
        base=base,
        batches=batches,
        options=[describe(k, block + 1, base, b) for b in batches],
    )


def choice(s, key, options, note):
    table = "\n".join(
        a + " " + " ".join(f"{v:.4g}" for v in row)
        for a, row in zip(ABC, options, strict=True)
    )
    msg = f"""Choose one batch of three labels to improve prediction by three nearest neighbors. Columns: distance to known examples, reduction in average target distance to nearest sample, spread of nearby labels.
{table}
{note}
One letter only."""
    return parse(s.query("26b", key, msg, "note", 8))


def index(options, j):
    return max(range(3), key=lambda p: options[p][j])


def losses(k, part, d):
    baseline = evaluate(k, part, d["base"])
    return [
        round(100 * evaluate(k, part, d["base"] + b) / baseline, 6)
        for b in d["batches"]
    ]


def summary(records):
    return {
        k: {
            a: dict(
                mean=avg(r["loss"][a] for r in records if r["k"] == k),
                worse=sum(r["loss"][a] > 100 for r in records if r["k"] == k),
            )
            for a in records[0]["loss"]
        }
        for k in DOMAINS
    }


def run(s):
    records = []
    for k in DOMAINS:
        for i in range(12):
            d = draw(k, i, 0)
            opts = d["options"]
            ans = {
                a: choice(s, f"{k}/{i}/{a}", opts, n)
                for a, n in dict(solo="", user=USER, hunter=HUNTER).items()
            }
            js = {a: ABC.index(x or "A") for a, x in ans.items()}
            js.update(cover=index(opts, 1), far=index(opts, 0))
            vs = losses(k, 1, d)
            records.append(
                dict(
                    k=k,
                    i=i,
                    design=d,
                    picks=ans,
                    errors=vs,
                    loss=dict(uniform=avg(vs), best=min(vs))
                    | {a: vs[j] for a, j in js.items()},
                )
            )
    return dict(
        sizes={k: list(map(len, split(k))) for k in DOMAINS},
        metrics=summary(records),
        records=records,
    )


if __name__ == "__main__":
    main(run)
