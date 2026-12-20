import json
from hashlib import sha256
from statistics import median
from probe_field import split
from probe_synthesis import audit
from split_pair import read, avg
from split_field import bits
from split_author import make, choices
from split_lock import passes as passes, assess
from forge_author import ROOT

LOCK = "176ecc5ac0f8057a3235c1c41ada18714eac51c2a1ceca36655f8d0d7a89930c"
CONTROLS = ("initial", "blank", "invert", "machine", "D")
STREAMS = "pair ledger menu guard translate rewire inspector author revise ballot lock".split()


def ledger():
    checks = {}
    for k in STREAMS:
        rows = list(
            map(json.loads, (ROOT / f"split_{k}.jsonl").read_text().splitlines())
        )
        checks[k] = audit(rows, json.loads((ROOT / f"split_{k}.json").read_text()))
    return dict(
        streams=checks,
        calls=sum(r["calls"] for r in checks.values()),
        tokens=list(map(sum, zip(*(r["tokens"] for r in checks.values())))),
    )


def dataset(k, p):
    src = split(k)[0]
    cuts = [median(col) for col in zip(*(x for _, x, _ in src))]

    def encode(rows):
        return [
            (bits(a > b for a, b in zip(x, cuts, strict=True)), y) for _, x, y in rows
        ]

    return len(cuts), encode(src), encode(split(k)[p])


def exclude(ps, i):
    return {
        a: (es[: 2 * i] + es[2 * i + 2 :] if len(es) == 10 else es)
        for a, es in ps.items()
    }


def parts(err, base):
    d = [b - e for e, b in zip(err, base, strict=True)]
    return [avg(max(x, 0) for x in d), avg(max(-x, 0) for x in d)]


def summary(ps, rs):
    rows = [assess(ps, r) for r in rs]
    return {a: avg(r[a] for r in rows) for a in rows[0]}


def evaluate(ps, rs):
    rows = [assess(ps, r) for r in rs]
    m = {a: avg(r[a] for r in rows) for a in rows[0]}

    def match(k):
        return avg(
            choices(x, r) == choices(y, r)
            for x, y in zip(ps["plain"], ps[k], strict=True)
            for r in rs
        )

    def gaps(t):
        return {a: round(t[a] - t["plain"], 6) for a in CONTROLS}

    return dict(
        metrics=m,
        passed=passes(m, CONTROLS),
        gaps=gaps(m),
        change={a: parts([r[a] for r in rows], [r["none"] for r in rows]) for a in m},
        match={a: match(a) for a in ("initial", "machine", "blank", "invert")},
        omit_group=[
            gaps(summary(ps, [r for r in rs if r["group"] != p])) for p in (1, 2, 3)
        ],
        omit_seed=[gaps(summary(exclude(ps, i), rs)) for i in range(5)],
    )


def run():
    if sha256((ROOT / "split_lock.json").read_bytes()).hexdigest() != LOCK:
        raise ValueError("changed policies")
    ps = read("lock")["policies"]
    records = {}
    for k in ("cpu", "bike"):
        records[k] = []
        for p in (1, 2, 3):
            data = dataset(k, p)
            for i in range(64):
                records[k].append(
                    make(data, f"split/final/{k}/{p}/{i}") | dict(group=p, i=i)
                )
    return dict(
        usage=ledger(),
        metrics={k: evaluate(ps, rs) for k, rs in records.items()},
        records=records,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
