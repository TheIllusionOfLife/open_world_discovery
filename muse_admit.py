import json
from muse_expand import match, known, novel, infer, world, avg, observe
from muse_arena import pick
from muse_menus import read
from functools import cache


def freq(z, q, b="1"):
    return sum(r[q] == b for r in z) / len(z) if z else 0


def probe(a, b, avail):
    return max(avail, key=lambda j: abs(freq(a, j) - freq(b, j)))


def accept(mode, u, v):
    return dict(base=False, always=True, conflict=u == 0 and v > 0, ratio=v > 2 * u)[
        mode
    ]


@cache
def machine(m, y, op):
    return known(list(m + y)), novel(list(m), list(y), op)


def outcome(m, y, r, op):
    base, new = machine(tuple(m), tuple(y), op)
    ids, avail, log = observe(m, y, r)
    a = match(base, log)
    b = match(new, log)
    q = probe(a, b, avail)
    z = pick(m, y, ids, avail, "B")

    def loss(p):
        return sum(x != v for x, v in zip(p, r[8:])) / 3

    result = {
        "regular": loss(infer(base, log | {z: r[z]}, base)),
        "two": loss(infer(base, log, base)),
    }
    for mode in ["base", "always", "conflict", "ratio"]:
        use = accept(mode, freq(a, q, r[q]), freq(b, q, r[q]))
        pool = base + new if use else base
        if mode != "base" and not match(pool, log | {q: r[q]}):
            pool = base + new
        result[mode] = loss(infer(pool, log | {q: r[q]}, base))
    return result


def reduce_rows(rs):
    return {a: avg(r[a] for r in rs) for a in rs[0]}


def evaluate(stage, i, old):
    m, y = world(stage, i)
    rows = []
    for t in read("witness")["records"]:
        if not t["use"]:
            continue
        pop = known(m + y) if old else novel(m, y, t["op"])
        rows.append(reduce_rows([outcome(m, y, r, t["choice"]) for r in pop]))
    return reduce_rows(rows)


def run():
    rows = {
        k: [evaluate("admit", i, k == "old") for i in range(48)] for k in ("old", "new")
    }
    return dict(metrics={k: reduce_rows(rs) for k, rs in rows.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
