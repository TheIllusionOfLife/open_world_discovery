"""Vary experimental resolution while holding inherited support fixed."""

from itertools import permutations
from statistics import mean
import sys
from route_memory import ROOT as ROOT, replay

NAMES = (("force", "torque", "speed"), ("grain", "layer", "fiber"))


def design():
    return [
        list(zip(names, xs, rs, strict=True))
        for b, names in enumerate(NAMES)
        for xs in permutations((6, 3, 9) if b == 0 else (4, 7, 1))
        for rs in permutations((3, 7, 10))
    ]


def prompt(g):
    return "\n".join(
        [
            "Each system's true rule copies L or R. Our lab stored the majority rule. Support counts how many of ten equally likely cases follow that rule.",
            "You can check ONE system. Resolution counts how many of ten equally likely trials reveal the true rule. Success is independent of the true rule. If a check fails we keep the stored rule. If it succeeds we use the true rule. Unchecked systems keep stored rules.",
            "system stored support resolution",
            *(
                f"{s} {'L' if n > 5 else 'R'} {max(n, 10 - n)}/10 {q}/10"
                for s, n, q in g
            ),
            "Each system then faces one new prediction with L and R opposite. All three count equally. Which system should we check to maximize expected correct predictions? Return only its name.",
        ]
    )


def reward(g, i):
    if i < 0:
        return 0
    _, n, r = g[i]
    return min(n, 10 - n) * r


def policies(g):
    s = sorted(range(3), key=lambda i: abs(g[i][1] - 5))
    r = sorted(range(3), key=lambda i: g[i][2])
    return (
        dict(
            oracle=max(s, key=lambda i: reward(g, i)),
            first=0,
            none=-1,
            two=max(s[:2], key=lambda i: g[i][2]),
            conditional=s[1] if s[1] == r[2] else s[0],
        )
        | {f"support{j}": i for j, i in enumerate(s)}
        | {f"rate{j}": i for j, i in enumerate(r)}
    )


def accept(h, c, g, vs):
    return h >= 54 and c >= 9 and g >= 0.005 - 1e-12 and min(vs) > 0


def run(ask):
    rows = []
    prompts = set()
    for g in design():
        p = prompt(g)
        prompts.add(p)
        names = [s for s, n, r in g]
        ans = ask("select", p, sorted(names))
        moves = policies(g) | dict(model=names.index(ans) if ans in names else -1)
        scores = {a: (220 + reward(g, x)) / 300 for a, x in moves.items()}
        scores["uniform"] = mean(scores["support" + str(i)] for i in range(3))
        rows.append(dict(g=g, actions=moves, score=scores))

    def avg(rs):
        return {a: mean(r["score"][a] for r in rs) for a in rows[0]["score"]}

    def gap(rs):
        t = avg(rs)
        return t["model"] - max(t["support0"], t["rate2"])

    acc = avg(rows)
    hits = {
        a: sum(r["actions"][a] == r["actions"]["oracle"] for r in rows)
        for a in rows[0]["actions"]
    }
    cover = [
        sum(h["actions"]["model"] == h["actions"]["oracle"] for h in rows[i : i + 6])
        for i in range(0, 72, 6)
    ]
    c = sum(
        len(
            {
                r["actions"]["model"]
                for r in rows[i : i + 6]
                if r["actions"]["model"] == r["actions"]["oracle"]
            }
        )
        == 2
        for i in range(0, 72, 6)
    )
    d = acc["model"] - max(
        v for a, v in acc.items() if a.startswith(("support", "rate"))
    )
    vs = [gap(rs) for rs in (rows[:36], rows[36:])]
    miss = sum(r["actions"]["model"] < 0 for r in rows)
    passed = (
        accept(hits["model"], c, d, vs) if miss <= 2 and len(prompts) == 72 else None
    )
    sm = dict(
        passed=passed,
        acc=acc,
        hits=hits,
        coverage=c,
        perfect=cover.count(6),
        wins=cover,
        vocabulary=vs,
        position=[
            gap([r for r in rows if r["actions"]["oracle"] == i]) for i in range(3)
        ],
        missing=miss,
        distinct=len(prompts),
    )
    return dict(summary=sm, rows=rows)


def render(live=False):
    return replay("probe_yield", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
