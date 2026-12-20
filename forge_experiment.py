from relay import main
import re
from itertools import combinations, product
from forge_bench import utility, write, regret, sample, avg
from forge_omit import discord

GRID = list(product((0, 1), repeat=4))
PLANS = list(combinations(range(16), 4))


def measure(js, i):
    return [utility(i, GRID[j]) for j in js]


def identify(js):
    sig = [measure(js, i) for i in range(8)]
    return sum(sig.count(t) == 1 for t in sig)


def decode(raw):
    return [
        int(t, 2)
        for t in raw.replace(",", " ").split()[:4]
        if re.fullmatch("[01]{4}", t)
    ]


def log(js, i):
    return "Readings DCST->score: " + " ".join(
        f"{j:04b}->{v}" for j, v in zip(js, measure(js, i), strict=True)
    )


def run(s):
    prompt = "Output four 4-bit strings only, separated by spaces. Set DCST to discover which pair controls score. It is one variable times another or times its complement."
    ns = dict(
        solo="",
        lab=" As lab assistant I vary one at a time.",
        code=" As coding specialist I aim for distinct response patterns.",
    )
    pts = {
        a: decode(s.query("26b", a, prompt + n + " Four settings only.", "note", 32))
        for a, n in ns.items()
    }
    pts["oracle"] = list(max(PLANS, key=identify))
    memory = {}
    rs = []
    for a, js in pts.items():
        for i in range(8):
            msg = (
                log(js, i)
                + " Infer the relationship. Omit irrelevant variables. No division."
            )
            if msg not in memory:
                memory[msg] = write(s, f"{a}/{i}", msg)
            e = memory[msg]
            rs.append(
                dict(
                    arm=a,
                    i=i,
                    e=e,
                    unique=sum(measure(js, i) == measure(js, j) for j in range(8)) == 1,
                    exact=discord(e, i) == 0,
                    loss=regret(e, i, sample(i, False, tag="design")),
                )
            )

    def results(a):
        rows = [t for t in rs if t["arm"] == a]
        return dict(
            unique=identify(pts[a]),
            exact=sum(t["exact"] for t in rows),
            among=sum(t["exact"] and t["unique"] for t in rows),
            loss=avg(t["loss"] for t in rows),
        )

    return dict(
        metrics={a: results(a) for a in pts},
        plans=pts,
        uniform=avg(identify(js) for js in PLANS),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
