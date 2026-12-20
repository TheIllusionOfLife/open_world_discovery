from relay import main
from itertools import product, combinations
from forge_author import score, parse, avg
from forge_bench import utility, clue, write, assess, report, VARS


def discord(e, i):
    if not parse(e):
        return 1
    pairs = [(utility(i, x), score(e, x)) for x in product((0, 0.5, 1), repeat=4)]
    return avg(
        int((a - b) * (c - d) <= 0)
        for (a, c), (b, d) in combinations(pairs, 2)
        if a != b
    )


def prompt(i, restrict, explain):
    msg = "Omit irrelevant variables. No division. "
    if restrict:
        msg += f"Only use {VARS[i % 4]} and {VARS[(i + 1) % 4]}. "
    if explain:
        msg += clue(i)
    return msg


def run(s):
    free = write(s, "free", prompt(0, False, False))
    rs = []
    for i in range(8):
        plans = {
            a: write(s, f"{i}/{a}", prompt(i, b, c))
            for a, b, c in [("names", 1, 0), ("meaning", 0, 1), ("both", 1, 1)]
        } | dict(free=free)
        rs.append(
            dict(
                i=i,
                plans=plans,
                loss=assess(i, plans, "omit"),
                ranking={a: discord(e, i) for a, e in plans.items()},
            )
        )
    return dict(
        metrics=report(rs),
        exact={a: sum(t["ranking"][a] == 0 for t in rs) for a in rs[0]["plans"]},
        invalid={a: sum(not parse(t["plans"][a]) for t in rs) for a in rs[0]["plans"]},
        records=rs,
    )


if __name__ == "__main__":
    main(run)
