import json
from itertools import product
from muse_arena import world, avg, pick, IDS
from muse_expand import known, match, novel, vote, OPS

PATHS = ["".join(z) for z in product("01", repeat=3)]


def trace(m, y, z, r=None):
    ids = IDS
    avail = list(IDS)
    log = {}
    for c, b in zip("BVB", z, strict=True):
        q = pick(m, y, ids or IDS, avail, c)
        avail.remove(q)
        log[q] = b if r is None else str(int(b) ^ int(r[q]))
        ids = [j for j in ids if m[q][j] == log[q]]
    return log


def weight(r, log, e):
    d = sum(r[q] != v for q, v in log.items())
    return e**d * (1 - e) ** (len(log) - d)


def loss(r, pred):
    return sum(a != b for a, b in zip(r[-3:], pred, strict=True)) / 3


def aggregate(rows):
    return {k: list(map(avg, zip(*(row[k] for row in rows)))) for k in rows[0]}


def evaluate(stage, i, e):
    m, y = world(stage, i)
    old = known(m + y)
    logs = [trace(m, y, z) for z in PATHS]

    def arm(new):
        sums = dict(old=[0.0] * 3, new=[0.0] * 3)
        for log in logs:
            fits = match(old, log)
            p = vote(fits or old)
            h = vote(fits or match(new, log) or old)
            for key, pop in zip(sums, (old, new)):
                for r in pop:
                    w = weight(r, log, e) / len(pop)
                    for j, v in enumerate([not fits, loss(r, p), loss(r, h)]):
                        sums[key][j] += w * v
        return sums

    return aggregate([arm(novel(m, y, a)) for a in OPS])


def summary(rows):
    t = aggregate(rows)
    a, b = t.values()
    return dict(
        **t,
        precision=b[0] / (3 * a[0] + b[0]),
        mixed=[(3 * u + v) / 4 for u, v in zip(a[1:], b[1:])],
    )


def run():
    rows = {
        e: [evaluate("retest-alarm", i, e) for i in range(48)]
        for e in [0, 0.01, 0.05, 0.1, 0.2]
    }
    return dict(metrics={e: summary(rs) for e, rs in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
