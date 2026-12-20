import json
from functools import cache
from collections import Counter
from forge_experiment import GRID, PLANS, measure
from forge_author import read


@cache
def laws():
    known = [tuple(measure(range(16), i)) for i in range(8)]
    pairs = [(0, 2), (1, 3)]
    return (
        known
        + [tuple(x[a] * x[b] for x in GRID) for a, b in pairs]
        + [tuple(x[a] * (1 - x[(a + 2) % 4]) for x in GRID) for a in range(4)]
    )


def signatures(qs):
    return [sum(v[j] << i for i, j in enumerate(qs)) for v in laws()]


def flips(p):
    return [(1 - p) ** (4 - i.bit_count()) * p ** i.bit_count() for i in range(16)]


def evaluate(qs, p):
    sig = signatures(qs)
    cnt = Counter(sig[:8])
    known = reject = accept = 0
    for m, w in enumerate(flips(p)):
        known += w * sum(m == 0 and cnt[a] == 1 for a in sig[:8]) / 8
        reject += w * sum(cnt[a ^ m] == 0 for a in sig[:8]) / 8
        accept += w * sum(cnt[a ^ m] > 0 for a in sig[8:]) / 6
    return dict(known=round(known, 7), reject=round(reject, 7), accept=round(accept, 7))


def balance(v):
    return round(min(v["known"], 1 - v["accept"]), 7)


def run():
    ref = read("experiment")["plans"]
    clean = [evaluate(q, 0) for q in PLANS]
    noisy = [evaluate(q, 0.1) for q in PLANS]
    best = PLANS[max(range(len(PLANS)), key=lambda i: balance(clean[i]))]
    ps = dict(code=ref["code"], oracle=ref["oracle"], balanced=best)
    return dict(
        count=sum(balance(v) >= 0.8 for v in clean),
        noisy_best=max(map(balance, noisy)),
        plans={
            a: dict(points=qs, clean=evaluate(qs, 0), noise=evaluate(qs, 0.1))
            for a, qs in ps.items()
        },
        frontier=sorted(
            [
                list(k) + [v]
                for k, v in Counter((t["known"], t["accept"]) for t in clean).items()
            ]
        ),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
