import json
from muse_arena import world, avg, pick, IDS
from muse_drift import predict
from itertools import combinations

OPS = ("and", "or", "xor")


def known(m):
    return ["".join(z) for z in zip(*m)]


def join(a, b, op):
    h = {"and": int.__and__, "or": int.__or__, "xor": int.__xor__}[op]
    return "".join(str(h(int(x), int(y))) for x, y in zip(a, b, strict=True))


def novel(m, y, op):
    return sorted(
        set(
            t
            for a, b in combinations(known(m + y), 2)
            if (t := join(a, b, op))[:8] not in known(m)
        )
    )


def observe(m, y, r, p="BV"):
    ids = list(IDS)
    avail = list(IDS)
    log = {}
    for c in p:
        q = pick(m, y, ids or IDS, avail, c)
        log[q] = r[q]
        avail.remove(q)
        ids = [i for i in ids if m[q][i] == r[q]]
    return ids, avail, log


def vector(y, r, ids):
    pred = predict(y, [int(i in (ids or IDS)) for i in IDS])
    return [
        int(not ids),
        int(bool(ids) and pred != r[8:]),
        sum(a != b for a, b in zip(pred, r[8:])) / len(y),
    ]


def trial(m, y, r):
    ids, avail, _ = observe(m, y, r)

    def extra(q):
        return vector(y, r, [i for i in ids if m[q][i] == r[q]])

    return dict(
        two=vector(y, r, ids),
        balance=extra(pick(m, y, ids or IDS, avail, "B")),
        random=list(map(avg, zip(*(extra(q) for q in avail)))),
    )


def aggregate(rows):
    return {a: list(map(avg, zip(*(r[a] for r in rows)))) for a in rows[0]}


def run():
    rows = {op: [] for op in ("known", *OPS)}
    for i in range(64):
        m, y = world("blind", i)
        for op in rows:
            pop = known(m + y) if op == "known" else novel(m, y, op)
            rows[op].append(aggregate([trial(m, y, r) for r in pop]))
    return dict(metrics={op: aggregate(v) for op, v in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
