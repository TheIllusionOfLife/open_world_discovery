import json
from muse_blind import world, novel, known, observe, avg, OPS


def match(pop, log):
    return [r for r in pop if all(r[j] == v for j, v in log.items())]


def vote(rows):
    return "".join(
        str(int(c.count("1") > len(c) / 2)) for c in zip(*(r[-3:] for r in rows))
    )


def infer(pop, log, fallback):
    return vote(match(pop, log) or fallback)


def compare(before, after, truth):
    gains = harm = loss = 0
    for b, a, t in zip(before, after, truth[-3:], strict=True):
        loss += a != t
        gains += b != t and a == t
        harm += b == t and a != t
    return [z / 3 for z in (loss, gains, harm)]


def pool(m, y):
    return {a: novel(m, y, a) for a in OPS}


def condition(m, y, op, old):
    base = known(m + y)
    adds = pool(m, y)
    data = base if old else adds[op]
    groups = dict(
        base=base,
        all=sorted(set(base + sum(adds.values(), []))),
        correct=base + adds[op],
        wrong=base + adds[OPS[(OPS.index(op) + 1) % 3]],
        replace=adds[op],
    )
    out = {k: [] for k in groups}
    for r in data:
        log = observe(m, y, r)[2]
        init = infer(base, log, base)
        for k, v in groups.items():
            out[k].append(compare(init, infer(v, log, base), r))
    return {k: list(map(avg, zip(*v))) for k, v in out.items()}


def run():
    rows = {
        op + str(old): [condition(*world("expand", i), op, old) for i in range(48)]
        for op in OPS
        for old in [True, False]
    }
    return dict(
        metrics={
            k: {a: list(map(avg, zip(*(r[a] for r in rs)))) for a in rs[0]}
            for k, rs in rows.items()
        },
        records=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
