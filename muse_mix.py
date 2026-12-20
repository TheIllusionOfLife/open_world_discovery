import json
from muse_admit import (
    freq,
    probe,
    accept,
    machine,
    read,
    reduce_rows,
    world,
    observe,
    pick,
    match,
    known as known,
)
from functools import cache
from muse_expand import vote


def mix(z, p):
    return (1 - p) * z[0] + p * z[1]


def cross(base, z):
    d = z[0] - base[0]
    g = base[1] - z[1]
    if g <= 0:
        return None
    return round(d / (d + g), 6) if d > 0 else 0


def trial(m, y, r, op):
    base, new = machine(tuple(m), tuple(y), op)
    ids, avail, log = observe(m, y, r)
    a = match(base, log)
    b = match(new, log)
    out = {}
    for name, q in [
        ("normal", pick(m, y, ids, avail, "B")),
        ("diag", probe(a, b, avail)),
    ]:
        u = freq(a, q, r[q])
        v = freq(b, q, r[q])
        x = match(a, {q: r[q]})
        z = match(b, {q: r[q]})
        for mode in ["base", "conflict", "ratio", "always"]:
            add = accept(mode, u, v) or (not x and mode != "base")
            pred = vote((x + z if add else x) or base)
            out[name + "/" + mode] = sum(i != j for i, j in zip(pred, r[8:])) / 3
    return out


def samples(stage, i, sub):
    m, y = world(stage, i)

    @cache
    def calc(op, a, old):
        base, new = machine(tuple(m), tuple(y), op)
        return reduce_rows([trial(m, y, r, a) for r in (base if old else new)])

    return [
        reduce_rows(
            [
                calc(t["op"], t["choice"] if sub else t["op"], old)
                for t in read("witness")["records"]
                if t["use"]
            ]
        )
        for old in (True, False)
    ]


def combine(rs):
    old, new = [reduce_rows(list(z)) for z in zip(*rs)]
    return {a: [old[a], new[a]] for a in old}


def stats(d):
    base = d["normal/base"]
    allowed = [a for a, z in d.items() if z[0] <= base[0] + 0.03]
    return dict(
        chosen=min(allowed, key=lambda a: mix(d[a], 0.25)),
        front={
            str(p): min(d, key=lambda a: mix(d[a], p)) for p in [0, 0.1, 0.25, 0.5, 1]
        },
        cross={a: cross(base, z) for a, z in d.items()},
        errors=d,
    )


def run():
    rows = {
        k: [samples("mix", i, k == "model") for i in range(48)]
        for k in ("model", "machine")
    }
    return dict(metrics={k: stats(combine(rs)) for k, rs in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
