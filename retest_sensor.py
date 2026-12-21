import json
from retest_alarm import (
    world,
    known,
    OPS,
    novel,
    trace,
    PATHS,
    match,
    weight,
    loss,
    aggregate,
    vote,
)
from retest_repair import suspect, flip, summary


def change(wrong, e, rho):
    p = 1 - e if wrong else e
    return [(1 - rho) * p, (1 - rho) * p * p, p]


def cross(stop, major, swap):
    if major >= swap:
        return 0
    if stop < swap:
        return None
    return (swap - major) / (stop - major)


def cell(i, e, rho):
    m, y = world("sensor", i)
    old = known(m + y)

    def arm(new):
        sums = dict(old=[0.0] * 4, new=[0.0] * 4)
        for z in PATHS:
            log = trace(m, y, z)
            if match(old, log):
                continue
            s = suspect(old, log)
            a = vote(match(new, log) or old)
            alt = flip(log, s)
            b = vote(match(old, alt) or match(new, alt) or old)
            for key, pop in zip(sums, (old, new)):
                for r in pop:
                    w = weight(r, log, e) / len(pop)
                    p = loss(r, a)
                    diff = loss(r, b) - p
                    for j, v in enumerate([0, *change(r[s] != log[s], e, rho)]):
                        sums[key][j] += w * (p + v * diff)
        return sums

    return aggregate([arm(novel(m, y, a)) for a in OPS])


def run():
    rows = {
        e: {p: [cell(i, e, p) for i in range(64)] for p in [0, 0.5, 1]}
        for e in [0.01, 0.05, 0.1, 0.2]
    }
    metrics = {
        e: {p: summary(rs) for p, rs in group.items()} for e, group in rows.items()
    }
    return dict(
        columns="stop once majority swap",
        thresholds={
            e: cross(a, c, d)
            for e, t in metrics.items()
            for a, b, c, d in [t[0]["mixed"]]
        },
        metrics=metrics,
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
