import json
from retest_alarm import world, known, OPS, novel, trace, PATHS, match, weight, avg, IDS
from retest_repair import suspect


def mass(old, new, log, e, u):
    return [
        prior * weight(r, log, e) / len(pop)
        for pop, prior in ((old, 1 - u), (new, u))
        for r in pop
    ]


def branches(pop, w, q, e):
    if q is None:
        yield w
    else:
        for v in "01":
            yield [
                a * ((1 - e) if r[q] == v else e) for a, r in zip(w, pop, strict=True)
            ]


def counts(pop, w):
    s = sum(w)
    for j in range(-3, 0):
        t = sum(a for a, r in zip(w, pop, strict=True) if r[j] == "1")
        yield s - t, t


def risk(pop, w, q, e):
    return sum(min(pair) for b in branches(pop, w, q, e) for pair in counts(pop, b)) / 3


def choose(pop, w, qs, e):
    return min(sorted(qs), key=lambda q: round(risk(pop, w, q, e), 14))


def paths(stage, i, alarm=False):
    m, y = world(stage, i)
    old = known(m + y)
    for z in PATHS:
        log = trace(m, y, z)
        if alarm and match(old, log):
            continue
        for a in OPS:
            yield old, novel(m, y, a), log


def study(i):
    sums = [0.0] * 6
    for old, new, log in paths("value", i, True):
        w = mass(old, new, log, 0.05, 0.25)
        pop = old + new
        v = [risk(pop, w, q, 0.05) for q in IDS]
        a = min(v[q] for q in log)
        b = min(v[q] for q in IDS if q not in log)
        for j, u in enumerate(
            [
                risk(pop, w, None, 0.05),
                v[suspect(old, log)],
                a,
                b,
                min(a, b),
                sum(w) * (b < a - 1e-14),
            ]
        ):
            sums[j] += u / len(OPS)
    return sums


def run():
    rows = [study(i) for i in range(48)]
    return dict(
        columns="stop suspect repeat fresh best strictly_fresh_mass",
        metrics=list(map(avg, zip(*rows))),
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
