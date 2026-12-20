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


def distinct_requests(rows):
    seen = {}
    keep = []
    for r in rows:
        key = json.dumps(r["body"], sort_keys=True)
        response = (r["raw"], r["reason"])
        if key not in seen:
            keep.append(r["key"])
            seen[key] = response
        elif response != seen[key]:
            raise ValueError("different responses to identical requests")
    return keep


def aligned_indices(name, arms, column):
    rows = map(json.loads, (ROOT / f"split_{name}.jsonl").read_text().splitlines())
    keys = distinct_requests(rows)
    by_arm = [
        [int(t.split("/")[column]) for t in keys if t.split("/")[1 - column] == a]
        for a in arms
    ]
    if not by_arm[0] or any(v != by_arm[0] for v in by_arm):
        raise ValueError("unpaired duplicate")
    return by_arm[0]


def sensitivity():
    from split_inspector import value
    from split_author import scores
    from split_select import family, probs

    panel = read("inspector")["records"]
    ids = aligned_indices("inspector", panel[0]["outputs"], 0)
    inspection = {
        a: avg(value(panel[i]["errors"][a]) for i in ids) for a in panel[0]["errors"]
    }
    study = read("author")
    order = aligned_indices("author", study["arms"], 1)
    proposals = {k: [es[i] for i in order] for k, es in study["arms"].items()}
    checks = {k: scores(es, study["records"]) for k, es in proposals.items()}
    table = read("select")["scores"]

    def selected(es, held):
        seq = sorted(
            es, key=lambda e: sum(z[0] for k, z in table[e].items() if k != held)
        )
        weights = probs(len(es), min(len(order), len(es)))
        return sum(w * table[e][held][0] for e, w in zip(seq, weights, strict=True))

    selection = {
        a: avg(selected(es, k) for k in study["records"])
        for a, es in (proposals | dict(linear=family(), fixed=["D"])).items()
    }
    return dict(
        inspector=dict(indices=ids, loss=inspection),
        author=dict(indices=order, scores=checks),
        selection=selection,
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
        sensitivity=sensitivity(),
        metrics={k: evaluate(ps, rs) for k, rs in records.items()},
        records=records,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
