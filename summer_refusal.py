"""Freeze summer acceptance before observing the following year's profiles."""

from fractions import Fraction as F
from itertools import permutations
from statistics import mean
import json
import cold_probe as c
import summer_screen
import latitude_rule as l
import site_pair as p
from sounding_choice import ROOT, read

SITES = [72206, 72249, 72317, 72456, 72649, 72634]
SHA = "44def1c9de3e9d5481ea02848010f342d54daf586495a3e71eadbb62e42d0878"
M = (6, 7, 8)
RIVALS = ("wrong", "pooled", "always", "never")


def early():
    data = read(ROOT / "site_pair.csv", p.SHA, [(i, 2024, 2025) for i in p.SITES])[
        :5
    ] + [l.load_sites()[2]]
    return [
        [r for r in rows if r[0][:4] == "2024" and int(r[0][4:6]) in M] for rows in data
    ]


def accept(n):
    return n > 0


def indices(n):
    if n < 12:
        raise ValueError("coverage")
    return [(2 * j + 1) * n // 24 for j in range(12)]


def groups(rows):
    days = [d for d, _ in rows]
    if days != sorted(set(days)) or len({d[:4] for d in days}) != 1:
        raise ValueError("dates")
    a = [[r for r in rows if int(r[0][4:6]) == m] for m in M]
    if sum(map(len, a)) != len(rows) or min(map(len, a)) < 12:
        raise ValueError("coverage")
    return a


def pair(book, h):
    v = p.outcomes(book, h)[1]
    return v[70], v[50]


def audit(book, rows):
    samples = [part[i] for part in groups(rows) for i in indices(len(part))]
    pairs = [pair(book, h) for _, h in samples]
    net = sum(b - a for a, b in pairs)
    info = dict(agree=0, both_wrong=0, help=0, harm=0)
    for (_, h), (before, after) in zip(samples, pairs, strict=True):
        i = book.encode(100, h[100])
        values = [book.decoder[100, r, i, book.encode(r, h[r])] for r in (70, 50)]
        if values[0] == values[1]:
            info["agree"] += 1
        elif before == after:
            info["both_wrong"] += 1
        else:
            info["help" if after else "harm"] += 1
    return dict(
        net=net,
        information=info,
        bit=accept(net),
        days=[d for d, _ in samples],
        outcomes=pairs,
    )


def score(book, rows):
    result = []
    for part in groups(rows):
        pairs = [pair(book, h) for _, h in part]
        result.append(
            dict(
                n=len(part),
                never=sum(x for x, y in pairs),
                always=sum(y for x, y in pairs),
                help=pairs.count((0, 1)),
                harm=pairs.count((1, 0)),
            )
        )
    return result


def rank(bits, diffs):
    value = sum(b * d for b, d in zip(bits, diffs))
    return sum(
        sum(b * d for b, d in zip(order, diffs)) >= value
        for order in permutations(bits)
    )


def contrast(bits, diffs):
    return [
        dict(own=d * b, wrong=d * F(sum(bits) - b, len(bits) - 1), always=d, never=F(0))
        for b, d in zip(bits, diffs, strict=True)
    ]


def deploy():
    return read(ROOT / "summer_refusal.csv", SHA, [(i, 2025, 2026) for i in SITES])


def run():
    book = c.fit(c.load()[0])
    data = deploy()
    studies = [audit(book, [r for r in rows if r[0][:4] == "2025"]) for rows in data]
    past = [audit(book, r)["bit"] for r in early()]
    pooled = accept(sum(x["net"] for x in studies))
    bits = [a["bit"] for a in studies]
    monthly = [score(book, [r for r in rows if r[0][:4] == "2026"]) for rows in data]

    def rate(rows, k):
        return mean(F(x[k], x["n"]) for x in rows)

    base = [rate(r, "never") for r in monthly]
    diffs = [rate(r, "always") - b for r, b in zip(monthly, base)]
    gains = contrast(bits, diffs)
    for g, d, f in zip(gains, diffs, past):
        g.update(pooled=d * pooled, historical=d * f, oracle=max(d, 0))
    avg = {k: mean(g[k] for g in gains) for k in gains[0]}
    delta = {k: avg["own"] - v for k, v in avg.items()}
    pos = rank(bits, diffs)
    passed = all(delta[k] >= F(1, 100) for k in RIVALS) and pos <= 144
    raw = [sum(x["always"] - x["never"] for x in r) for r in monthly]
    net = {
        k: sum((b - v) * n for b, n in zip(bits, raw))
        for k, v in [("never", 0), ("always", 1)]
    }
    top = sum(sorted(diffs, reverse=True)[: sum(bits)], F(0)) / len(bits)
    return dict(
        summary=dict(
            n=sum(x["n"] for r in monthly for x in r),
            bits=bits,
            past=past,
            pooled=pooled,
            pilot_information={
                k: sum(x["information"][k] for x in studies)
                for k in studies[0]["information"]
            },
            pilot=[x["net"] for x in studies],
            follow_gain=list(map(float, diffs)),
            correct_sign=[b == (d > 0) for b, d in zip(bits, diffs)],
            accuracy={k: float(v + mean(base)) for k, v in avg.items()},
            gains={k: float(v) for k, v in delta.items()},
            rank=pos,
            fraction=pos / 720,
            passed=passed,
            raw_net=net,
            per_reading={k: v / 1512 for k, v in net.items()},
            best_same_count=float(top + mean(base)),
            achievable=top >= F(1, 100)
            and top - mean(diffs) >= F(1, 100)
            and rank(
                [
                    i
                    in sorted(range(6), key=diffs.__getitem__, reverse=True)[
                        : sum(bits)
                    ]
                    for i in range(6)
                ],
                diffs,
            )
            <= 144,
        ),
        screen=summer_screen.budget(SITES, studies, data),
        omit={
            k: [
                float(mean(g["own"] - g[k] for j, g in enumerate(gains) if i != j))
                for i in range(6)
            ]
            for k in RIVALS
        },
        sites={
            s: dict(audit=u, deployment=r) for s, u, r in zip(SITES, studies, monthly)
        },
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
