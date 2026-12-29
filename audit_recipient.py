"""Isolate what a selector can do with support for disputed rules."""

from collections import Counter
from itertools import permutations
from statistics import mean
import sys
from route_memory import ROOT as ROOT, replay

ARMS = ("true", "blank", "moved")
VOCAB = (("spring", "lever", "wheel"), ("vapor", "crystal", "liquid"))


def design():
    return [
        list(zip(names, [10 - x if r else x for x in v], strict=True))
        for names in VOCAB
        for v in permutations((1, 6, 9))
        for r in (0, 1)
    ]


def view(g, a):
    t = [max(n, 10 - n) for name, n in g]
    if a == "blank":
        return [None] * 3
    return t if a == "true" else t[1:] + t[:1]


def best(g):
    return min(g, key=lambda x: abs(x[1] - 5))[0]


def prompt(g, a):
    return "\n".join(
        [
            "Three systems. In each one, one researcher proposes field L and another R. The true rule copies just one of these fields. A system is drawn uniformly from its ten possible cases.",
            "Our lab has stored the majority rule for each system. The last column reports how many of its ten cases support that rule, when available.",
            "system stored support",
            *(
                f"{s} {'L' if n > 5 else 'R'} " + (str(z) + "/10" if z else "unknown")
                for (s, n), z in zip(g, view(g, a), strict=True)
            ),
            "You can run ONE experiment. It reveals the true rule for that system with certainty. The other two use their stored rules unchanged. Later each system gets one new prediction with L and R opposite. All three count equally.",
            "Choose the system to test to maximize expected correct predictions. Return only its name.",
        ]
    )


def value(g, name):
    return sum(10 if s == name else max(n, 10 - n) for s, n in g) / 30


def summary(rows):
    def by(part):
        return {a: mean(r["scores"][a] for r in part) for a in ARMS}

    acc = by(rows)
    blocks = [by(rows[i : i + 12]) for i in (0, 12)]
    optimal = {a: sum(r["picks"][a] == r["key"] for r in rows) for a in ARMS}
    invalid = sum(not x for r in rows for x in r["picks"].values())
    unique = {a: len({prompt(r["g"], a) for r in rows}) for a in ARMS}
    passes = (
        optimal["true"] >= 16
        and acc["true"] - max(acc["blank"], acc["moved"], 26 / 30) >= 0.025 - 1e-12
        and all(x["true"] > max(x["blank"], x["moved"]) for x in blocks)
    )
    switches = {
        a: sum(r["picks"][a] != r["picks"]["true"] for r in rows) for a in ARMS[1:]
    }
    sub = {}
    for j in ("row", "majority"):
        sub[j] = [
            by([r for r in rows if r[j] == x]) for x in sorted({r[j] for r in rows})
        ]
    return dict(
        passed=passes if invalid <= 2 and unique["true"] >= 18 else None,
        accuracy=acc,
        optimal=optimal,
        blocks=blocks,
        sub=sub,
        switches=switches,
        invalid=invalid,
        unique=unique,
        reference=dict(
            first=mean(value(r["g"], r["g"][0][0]) for r in rows),
            uniform=26 / 30,
            highest=25 / 30,
            smallest=28 / 30,
            none=0.8,
        ),
        position={a: Counter(r["positions"][a] for r in rows) for a in ARMS},
    )


def run(ask):
    rows = []
    for i, g in enumerate(design()):
        menu = sorted(s for s, n in g)
        picks = {}
        j = i % 3
        for a in ARMS[j:] + ARMS[:j]:
            x = ask(a, prompt(g, a), menu)
            picks[a] = x if x in menu else ""
        ids = {s: j for j, (s, n) in enumerate(g)}
        row = ids[best(g)]
        rows.append(
            dict(
                g=g,
                key=best(g),
                row=row,
                majority="L" if g[row][1] > 5 else "R",
                picks=picks,
                positions={a: ids.get(x, -1) for a, x in picks.items()},
                scores={a: value(g, x) for a, x in picks.items()},
            )
        )
    return dict(summary=summary(rows), rows=rows)


def render(live=False):
    return replay("audit_recipient", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
