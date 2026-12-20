from functools import cache
from random import Random
from itertools import combinations, product
import re
from probe_design import avg
from relay import main

GATES = ("majority", "one", "unanimous")
ARMS = ("history", "score", "reverse", "witness")
TRIPLES = list(combinations(range(6), 3))
LOGIC = dict(
    majority="at least two are on",
    one="exactly one is on",
    unanimous="all three are equal (all off or all on)",
)


@cache
def sets(i):
    rng = Random(f"replica/{i}")
    rows = []
    while len(rows) < 270:
        ids = tuple(sorted(rng.sample(range(20), 8)))
        if ids not in rows:
            rows.append(ids)
    return tuple(rows[:20]), tuple(rows[20:])


@cache
def board(g):
    def col(x):
        ns = [sum(x[j] for j in ids) for ids in TRIPLES]
        return tuple(
            int({"majority": n >= 2, "one": n == 1, "unanimous": n in (0, 3)}[g])
            for n in ns
        )

    return tuple(
        [col((*x, sum(x) % 2 ^ b)) for x in product((0, 1), repeat=5)] for b in (0, 1)
    )


@cache
def group(g, ids):
    if len(ids) == 1:
        return 0.0
    n = len(ids)
    return (
        100 * sum((s := sum(y[h] for h in ids)) * (n - s) / n for y in board(g)[1]) / 32
    )


def signatures(g, p):
    t, _ = board(g)
    return [tuple(t[j][h] for j in p if j is not None) for h in range(20)]


def score(g, p, rows):
    sig = signatures(g, p)
    total = 0
    for ids in rows:
        buckets = {}
        for h in ids:
            buckets.setdefault(sig[h], []).append(h)
        total += sum(group(g, tuple(v)) for v in buckets.values())
    return round(total / (8 * len(rows)), 6)


def witness(g, p, train):
    sig = signatures(g, p)
    names = ["".join("ABCDEF"[j] for j in ids) for ids in TRIPLES]
    for ids in train:
        for h, other in combinations(ids, 2):
            if sig[h] == sig[other]:
                return names[h] + "/" + names[other]
    return "none"


def decode(msg):
    ts = msg.replace(",", " ").split()
    return [
        int(x, 2) if re.fullmatch("[01]{5}", x) else None for x in (ts + [""] * 4)[:4]
    ]


def design(s, g, i, key, history):
    msg = f"""Data only. No explanation. Exactly four five-bit strings separated by spaces.
Unknown three wires from ABCDEF. Output 1 if {LOGIC[g]}. Set ABCDE. F is {"the parity bit" if i % 2 == 0 else "1 if an odd number of ABCDE are on and 0 otherwise"}. Choose four trials to separate possible triples and predict outputs when F flips. Improve prior attempts. Lower loss wins.
{history}
Only the four settings."""
    return decode(s.query("26b", f"{i}/{key}", msg, "note", 40))


def assess(g, plans, train, test):
    fit = [score(g, p, train) for p in plans]
    pick = fit.index(min(fit))
    worst = fit.index(max(fit))
    held = [score(g, p, test) for p in plans]
    return dict(
        plans=plans,
        fit=fit,
        held=held,
        pick=pick,
        best=held[pick],
        last=held[-1],
        worst=held[worst],
        average=avg(held),
        invalid=sum(None in p for p in plans),
    )


def episode(s, i):
    g = GATES[i // 2]
    train, test = sets(i)
    first = design(s, g, i, "first", "")
    arms = {}
    for arm in ARMS:
        plans = [first]
        lines = []
        for j in range(4):
            p = plans[-1]
            text = " ".join(f"{v:05b}" if v is not None else "?" for v in p)
            v = score(g, p, train)
            if arm != "history":
                text += f" error {(25 - v if arm == 'reverse' else v):.3f}"
            if arm == "witness":
                text += " cannot distinguish " + witness(g, p, train)
            lines.append(text)
            plans.append(design(s, g, i, f"{arm}/{j}", "\n".join(lines)))
        arms[arm] = assess(g, plans, train, test)
    rng = Random(f"random/{i}")
    random = [
        assess(g, [rng.sample(range(32), 4) for _ in range(5)], train, test)
        for _ in range(20)
    ]
    return dict(
        i=i,
        gate=g,
        arms=arms,
        random=avg(t["average"] for t in random),
        screened=avg(t["best"] for t in random),
        selection=[t["best"] for t in random],
    )


def run(s):
    records = [episode(s, i) for i in range(6)]
    metrics = {
        a: {
            k: avg(t["arms"][a][k] for t in records)
            for k in ("last", "average", "best", "worst", "invalid")
        }
        for a in ARMS
    }
    return dict(
        metrics=metrics,
        random=avg(t["random"] for t in records),
        screened=avg(t["screened"] for t in records),
        wins=sum(
            t["arms"]["score"]["last"]
            < min(t["arms"][a]["last"] for a in ("history", "reverse"))
            for t in records
        ),
        records=records,
    )


if __name__ == "__main__":
    main(run)
