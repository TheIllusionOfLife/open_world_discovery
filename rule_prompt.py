"""A peer procedure for selective overrides in experimental design."""

import sys
from statistics import mean
from probe_yield import prompt, policies, reward, ROOT as ROOT, replay

ARMS = ("rule", "generic", "solo")
RATES = ((6, 9, 10), (3, 9, 10), (10, 6, 9), (3, 10, 9))
NAMES = (("stone", "metal", "wood"), ("orbit", "phase", "field"))
RULE = "For each system subtract its support count from ten, then multiply that difference by its resolution count. Test the system with the largest product."
GENERIC = "For each system read the two displayed counts carefully, then compare the systems before making your choice. Test the system that best achieves the goal."


def design():
    out = []
    for i, names in enumerate(NAMES):
        for j in range(3):
            for rates in RATES:
                data = list(zip((6, 2, 9) if not i else (4, 8, 1), rates, strict=True))
                out.append(
                    [
                        (s, *row)
                        for s, row in zip(names, data[j:] + data[:j], strict=True)
                    ]
                )
    return out


def show(g, a):
    if a == "solo":
        return prompt(g)
    text = RULE if a == "rule" else GENERIC
    head, tail = prompt(g).rsplit("\n", 1)
    return head + "\nPeer advice: " + text + "\n" + tail


def passes(hits, gain):
    return hits[0] >= 8 and hits[1] >= 9 and gain >= 0.005 - 1e-12


def score(rows, primary, rivals):
    def acc(a, rs):
        return mean(r["score"][a] for r in rs)

    sets = [[r for r in rows if r["aligned"] == x] for x in (False, True)]

    def hit(r, a):
        return r["actions"][a] == r["actions"]["oracle"]

    accuracy = {a: acc(a, rows) for a in rows[0]["score"]}
    hits = {a: [sum(hit(r, a) for r in rs) for rs in sets] for a in accuracy}

    def changes(rs, a):
        return [
            sum(hit(r, primary) and not hit(r, a) for r in rs),
            sum(hit(r, a) and not hit(r, primary) for r in rs),
            sum(r["actions"][primary] != r["actions"][a] for r in rs),
        ]

    return dict(
        accuracy=accuracy,
        hits=hits,
        changes={a: [changes(rs, a) for rs in sets] for a in rivals},
        by_block=[
            {a: acc(a, rs) for a in (primary, *rivals)} for rs in (rows[:12], rows[12:])
        ],
        position=[
            sum(hit(r, primary) and r["actions"]["oracle"] == i for r in rows)
            for i in range(3)
        ],
    )


def run(ask):
    rows = []
    seen = set()
    missing = 0
    for i, g in enumerate(design()):
        names = [t[0] for t in g]
        j = i % 3
        moves = policies(g)
        for a in ARMS[j:] + ARMS[:j]:
            p = show(g, a)
            seen.add(p)
            ans = ask(a, p, sorted(names))
            missing += ans not in names
            moves[a] = names.index(ans) if ans in names else -1
        rows.append(
            dict(
                g=g,
                aligned=moves["oracle"] == moves["rate2"],
                actions=moves,
                score={a: (230 + reward(g, x)) / 300 for a, x in moves.items()},
            )
        )
    rivals = ("generic", "solo", "rate2", "support0")
    s = score(rows, "rule", rivals)
    gain = s["accuracy"]["rule"] - max(s["accuracy"][a] for a in rivals)
    passed = (
        passes(s["hits"]["rule"], gain) if len(seen) == 72 and missing <= 2 else None
    )
    return dict(
        summary=dict(passed=passed, missing=missing, unique=len(seen), **s), rows=rows
    )


def render(live=False):
    return replay("rule_prompt", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
