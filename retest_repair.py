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


def flip(log, q):
    return log | {q: str(1 - int(log[q]))}


def suspect(old, log):
    return max(log, key=lambda q: len(match(old, flip(log, q))))


def recheck(actual, observed, e):
    return e if actual == observed else 1 - e


def evaluate(stage, i, e):
    m, y = world(stage, i)
    old = known(m + y)
    logs = [log for z in PATHS if not match(old, log := trace(m, y, z))]

    def arm(new):
        sums = dict(old=[0.0] * 7, new=[0.0] * 7)
        for log in logs:

            def pred(t):
                return vote(match(old, t) or match(new, t) or old)

            p = pred(log)
            rev = {q: pred(flip(log, q)) for q in log}
            s = suspect(old, log)
            for key, pop in zip(sums, (old, new)):
                for r in pop:
                    w = weight(r, log, e) / len(pop)
                    base = loss(r, p)
                    err = {
                        q: base + recheck(r[q], log[q], e) * (loss(r, v) - base)
                        for q, v in rev.items()
                    }
                    for j, v in enumerate(
                        [1, base, *err.values(), err[s], sum(err.values()) / 3]
                    ):
                        sums[key][j] += w * v
        return sums

    return aggregate([arm(novel(m, y, a)) for a in OPS])


def summary(rows):
    t = aggregate(rows)
    return dict(**t, mixed=[round((3 * u + v) / 4, 7) for u, v in zip(*t.values())])


def run():
    rows = {
        e: [evaluate("repair", i, e) for i in range(64)] for e in [0, 0.05, 0.1, 0.2]
    }
    return dict(
        columns="alarm none first middle last suspect random",
        metrics={e: summary(rs) for e, rs in rows.items()},
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
