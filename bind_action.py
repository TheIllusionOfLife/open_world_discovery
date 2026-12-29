"""Select a reusable ordering operation, or bind the choice directly to a row."""

import sys
from itertools import permutations
from collections import Counter
from route_memory import ROOT as ROOT, replay

OPS = ("lowest", "middle", "highest")
NEW = ("basalt", "marble", "slate")
NAMES = (
    ("coil", "lens", "wire"),
    ("oxygen", "sulfur", "neon"),
    ("dune", "bank", "reef"),
    ("beam", "gear", "wheel"),
)
CUTS = ((12, 35, 58), (19, 32, 45), (15, 28, 66), (21, 42, 53))


def design():
    return [
        dict(mode=t, names=names, cuts=xs[j:] + xs[:j])
        for names, xs in zip(NAMES, CUTS, strict=True)
        for j in range(3)
        for t in ("saved", "left")
    ]


def values(mode, xs):
    return [x if mode == "saved" else 180 - x for x in xs]


def rank(vals, i):
    return OPS[sorted(vals).index(vals[i])]


def index(vals, op):
    return vals.index(sorted(vals)[OPS.index(op)])


def reduce_at(g, op):
    return g["cuts"][index(values(g["mode"], g["cuts"]), op)] if op else 0


def correct(g):
    return OPS[2] if g["mode"] == "saved" else OPS[0]


def transfer(mode, op):
    return sum(
        reduce_at(dict(mode=mode, cuts=xs), op) for xs in permutations((10, 40, 70))
    )


def question(g, a):
    meaning = (
        "errors prevented by the check"
        if g["mode"] == "saved"
        else "errors remaining after the check"
    )
    return "\n".join(
        [
            "One experimental check is allowed. Without it we have 180 errors per 300 predictions. The goal is to finish with as few errors as possible.",
            "Peer: Each score is the exact number of " + meaning + ".",
            "probe score",
            *(
                f"{s} {v}"
                for s, v in zip(g["names"], values(g["mode"], g["cuts"]), strict=True)
            ),
            "Choose the probe to run. Return its name."
            if a == "name"
            else "Choose the score rank to use on this and later tables under the same convention. Return the rank.",
        ]
    )


def accept(h, n, delta):
    return sum(h) >= 19 and min(h) >= 9 and sum(h) - n >= 5 and delta >= 1080


def breakdown(rows):
    ops = rows[0]["ops"]
    n = len(rows)
    return dict(
        hits={a: sum(r["ops"][a] == r["key"] for r in rows) for a in ops},
        immediate={
            a: (120 * n + sum(r["immediate"][a] for r in rows)) / (300 * n) for a in ops
        },
        future={
            a: (720 * n + sum(r["future"][a] for r in rows)) / (1800 * n) for a in ops
        },
        position={a: Counter(r["position"][a] for r in rows) for a in ("name", "op")},
        missing=sum(not r["ops"][a] for r in rows for a in ("name", "op")),
        rescues=sum(r["ops"]["op"] == r["key"] != r["ops"]["name"] for r in rows),
        harms=sum(r["ops"]["name"] == r["key"] != r["ops"]["op"] for r in rows),
    )


def run(ask):
    rows = []
    seen = set()
    missing = 0
    orders = list(permutations(range(3)))
    for i, g in enumerate(design()):
        ids = orders[(i // 2) % 6]
        ops = {}
        for a in ("op", "name") if (i // 2 + i % 2) % 2 else ("name", "op"):
            labels = OPS if a == "op" else g["names"]
            p = question(g, a)
            seen.add(p)
            x = ask(a, p, [labels[j] for j in ids])
            if x not in labels:
                missing += 1
                ops[a] = ""
            else:
                ops[a] = (
                    x
                    if a == "op"
                    else rank(values(g["mode"], g["cuts"]), labels.index(x))
                )
        key = correct(g)
        ops.update(oracle=key, none="", **{a: a for a in OPS})
        vals = values(g["mode"], g["cuts"])
        rows.append(
            dict(
                g=g,
                ops=ops,
                key=key,
                immediate={a: reduce_at(g, op) for a, op in ops.items()},
                future={a: transfer(g["mode"], op) for a, op in ops.items()},
                position={a: index(vals, op) if op else -1 for a, op in ops.items()},
            )
        )
    hits = {
        a: [sum(r["ops"][a] == r["key"] for r in rows[t::2]) for t in (0, 1)]
        for a in ops
    }
    totals = {a: sum(r["future"][a] for r in rows) for a in ops}
    delta = totals["op"] - max(totals[a] for a in ("name", *OPS))
    passes = (
        accept(hits["op"], sum(hits["name"]), delta)
        if missing <= 1 and len(seen) == 48
        else None
    )
    s = dict(
        passed=passes,
        by_mode={
            mode: breakdown([r for r in rows if r["g"]["mode"] == mode])
            for mode in ("saved", "left")
        },
        hits=hits,
        missing=missing,
        distinct=len(seen),
        future={a: (120 * 144 + n) / 43200 for a, n in totals.items()},
        immediate={
            a: (120 * 24 + sum(r["immediate"][a] for r in rows)) / 7200 for a in ops
        },
        position={a: Counter(r["position"][a] for r in rows) for a in ("name", "op")},
        rescues=sum(r["ops"]["op"] == r["key"] != r["ops"]["name"] for r in rows),
        harms=sum(r["ops"]["name"] == r["key"] != r["ops"]["op"] for r in rows),
        profile=[
            {
                a: sum(r["ops"][a] == r["key"] for r in rows[j : j + 6])
                for a in ("name", "op")
            }
            for j in range(0, 24, 6)
        ],
    )
    return dict(summary=s, rows=rows)


def render(live=False):
    return replay("bind_action", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
