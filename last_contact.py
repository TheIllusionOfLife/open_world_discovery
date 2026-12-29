"""Withdraw even the fresh nomination channel before a long series of local decisions."""

from statistics import mean
from hashlib import sha256
from collections import defaultdict
import csv
import json
from two_bit_prior import ROOT, learn
from spread_days import nominate

HOURS = (2, 8, 12, 20)
DATA = ROOT / "contact_air.csv"


def load():
    if (
        sha256(DATA.read_bytes()).hexdigest()
        != "08fad6e83d65293d885ff143c1a05b78ec0f423969cb9cc1cde46e0537fef4fb"
    ):
        raise ValueError("unexpected source")
    table = defaultdict(dict)
    with DATA.open() as f:
        for r in csv.DictReader(f):
            words = r["windows"].split()
            table[r["month"]][r["station"]] = [
                [tuple(map(int, v)) for v in words[j::4] if v != "-"] for j in range(4)
            ]
    return [table[m] for m in sorted(table)]


def pool(months, s, j):
    return [x for m in months for t in m if s != t for x in m[t][j]]


def freeze(data, stop):
    return {
        s: [nominate(pool(data[:stop], s, j), k) for k in (5, 6) for j in range(4)]
        for s in data[0]
    }


def verify(day, k, lhs, rhs, prefer):
    n = len(day)
    if lhs == rhs:
        return [lhs] * n
    vals = []
    for i in range(n):
        sample = [day[(i + t * n // 4) % n] for t in range(4)]
        v = sum((x[rhs] == x[k]) - (x[lhs] == x[k]) for x in sample)
        vals.append(rhs if v > 0 or (prefer and not v) else lhs)
    return vals


def decisions(train, day, old, now, k, bit):
    a, r = sorted(range(1, 5), key=lambda j: -sum(x[j] == x[k] for x in train))[:2]
    arms = {
        "stale": (old, bit),
        "refresh": (now, bit),
        "co": (4, bit),
        "runner": (r, 0),
        "matched": (r, bit),
    }
    forecasts = {s: verify(day, k, a, b, t) for s, (b, t) in arms.items()}
    forecasts.update(local=[a] * len(day), direct=[4] * len(day), raw=[old] * len(day))
    return a, forecasts, {s: b != a for s, (b, t) in arms.items()}


def period(data, i, frozen, bits):
    rows = []
    excluded = []
    for s in data[i]:
        for j in range(4):
            train, day, test = [d[s][j] for d in data[i : i + 3]]
            others = pool([data[i]], s, j)
            if not others or min(map(len, (train, day, test))) < 8:
                excluded.append([s, j, len(train), len(day), len(test)])
                continue
            for k, bit in zip((5, 6), bits, strict=True):
                old = frozen[s][(k - 5) * 4 + j]
                now = nominate(others, k)
                local, acts, cost = decisions(train, day, old, now, k, bit)
                hits = {a: sum(x[a] == x[k] for x in test) for a in range(1, 5)}
                values = [hits[a] for a in acts["stale"]]
                changed = {
                    a: mean(u != v for u, v in zip(seq, acts["stale"], strict=True))
                    for a, seq in acts.items()
                }
                scores = {
                    a: sum(hits[t] for t in seq) / (len(day) * len(test))
                    for a, seq in acts.items()
                }
                moves = [
                    x - hits[t] for x, t in zip(values, acts["refresh"], strict=True)
                ]
                rows.append(
                    dict(
                        site=s,
                        j=j,
                        k=k,
                        n=len(day),
                        old=old,
                        now=now,
                        local=local,
                        paid=cost,
                        changed=changed,
                        score=scores,
                        rescue=mean(x > 0 for x in moves),
                        loss=mean(x < 0 for x in moves),
                        tests=len(test),
                    )
                )
    return dict(i=i, rows=rows, excluded=excluded)


def accept(delta, move, g):
    if delta < 0.1 or move < 0.03:
        return None
    return (
        g["refresh"] >= -0.002
        and min(g["co"], g["local"], g["runner"]) >= 0.001
        and min(g["direct"], g["raw"]) > 0
    )


def comparisons(stats):
    out = {}
    score = stats["stale"]["accuracy"]
    for key in ("refresh", "local", "runner", "co", "direct", "raw"):
        control = stats[key]["accuracy"]
        margin = stats[key].get("gain", score - control)
        floor = {"refresh": -0.002, "direct": 0, "raw": 0}.get(key, 0.001)
        out[key] = dict(
            stored_accuracy=score,
            comparator_accuracy=control,
            higher_accuracy=key
            if score < control
            else "stale"
            if score > control
            else "tie",
            stored_minus_comparator=margin,
            floor=floor,
            strict=floor == 0,
            met=margin > 0 if floor == 0 else margin >= floor,
        )
    return out


def summarize(blocks):
    if not all(b["rows"] for b in blocks):
        return dict(passed=None)
    rows = [r for b in blocks for r in b["rows"]]

    def avg(f, key=None, v=None):
        subset = [[r for r in b["rows"] if key is None or r[key] == v] for b in blocks]
        return mean(mean(map(f, rs)) for rs in subset if rs) if any(subset) else None

    changed = avg(lambda r: r["old"] != r["now"])
    stats = {}
    for a in rows[0]["score"]:

        def gain(r, arm=a):
            return r["score"]["stale"] - r["score"][arm]

        ds = [mean(map(gain, b["rows"])) for b in blocks]
        stats[a] = dict(
            accuracy=avg(lambda r: r["score"][a]),
            gain=mean(ds),
            change=avg(lambda r: r["changed"][a]),
            wlt=[sum(x > 0 for x in ds), sum(x < 0 for x in ds), ds.count(0)],
            leave=[(sum(ds) - x) / (len(ds) - 1) for x in (max(ds), min(ds))],
            target=[avg(gain, "k", k) for k in (5, 6)],
            slot=[avg(gain, "j", j) for j in range(4)],
            labels=4 * sum(r["paid"].get(a, False) for r in rows),
            full=sum(r["n"] for r in rows if r["paid"].get(a, False)),
        )
    passed = accept(
        changed, stats["refresh"]["change"], {a: x["gain"] for a, x in stats.items()}
    )
    return dict(
        passed=passed,
        comparisons=comparisons(stats),
        count=len(rows),
        changed=changed,
        co=avg(lambda r: r["old"] == 4),
        rescue=avg(lambda r: r["rescue"]),
        loss=avg(lambda r: r["loss"]),
        predictions=sum(r["tests"] for r in rows),
        stats=stats,
    )


def run():
    v = load()
    frozen = freeze(v, 13)
    bits = learn()["bits"]
    blocks = [period(v, i, frozen, bits) for i in range(13, 44, 3)]
    return dict(summary=summarize(blocks), bits=bits, frozen=frozen, blocks=blocks)


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
