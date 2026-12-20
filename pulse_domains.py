from functools import cache
from hashlib import sha256
from random import Random
import json
from shake_lab import NAMES, feature, residual, rmse
from shake_plateau import ROOT

IDS = range(8)
HASHES = {
    "air": "0aeabfa685696dd9657061fbdc38ce19db00f93cd37dfba01738b606c8285925",
    "yacht": "e49419685cd7e6d84f6a4b6405cd052b1922e8c1df10d2ca4660adf1c0329bfd",
}


def name(i):
    return "air" if i < 4 else "yacht"


def group(i, r):
    return r[1:-1] if i < 4 else r[:-2]


@cache
def parts(i):
    k = name(i)
    src = (ROOT / f"pulse_{k}.txt").read_bytes()
    if sha256(src).hexdigest() != HASHES[k]:
        raise ValueError("data mismatch")
    data = [tuple(map(float, line.split())) for line in src.splitlines()]
    keys = sorted({group(i, r) for r in data})
    Random("hold/" + k).shuffle(keys)
    n = round(len(keys) / 5)
    held = set(keys[:n])
    dev = set(keys[n + i % 4 :: 4])
    out = ([], [], [])
    for r in data:
        g = group(i, r)
        out[2 if g in held else int(g in dev)].append(r)
    return tuple(tuple(x) for x in out)


@cache
def rows(i, hold=False):
    train, dev, test = parts(i)
    idx = list(range(len(train[0]) - 1))
    Random(f"perm/{i}").shuffle(idx)
    lo = list(map(min, zip(*train)))
    hi = list(map(max, zip(*train)))

    def encode(data):
        return tuple(
            tuple(1 + (r[j] - lo[j]) / (hi[j] - lo[j]) for j in idx) for r in data
        )

    return encode(train), encode(test if hold else dev)


@cache
def err(i, expr, hold=False):
    train, dev, test = parts(i)
    x, y = rows(i, hold)
    all_x = x + y
    target = [r[-1] for r in train + (test if hold else dev)]
    try:
        col = [feature(expr, r) for r in all_x]
    except IndexError as exc:
        raise ValueError("missing column") from exc
    return tuple(
        residual(target, [[1.0] * len(all_x), *zip(*all_x), col], len(x))[len(x) :]
    )


@cache
def loss(i, expr, hold=False):
    return rmse(err(i, expr, hold))


def names(i):
    return NAMES[: len(parts(i)[0][0]) - 1]


def run():
    return [
        dict(
            i=i,
            columns=names(i),
            sizes=list(map(len, parts(i))),
            groups=[len({group(i, r) for r in d}) for d in parts(i)],
            base=loss(i, "0"),
        )
        for i in IDS
    ]


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
