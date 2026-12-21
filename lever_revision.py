from muse_session import main
from lever_stories import RULES, story, call
from lever_advice import PAIRS, IDS, log
from lever_branch import read


def points(a, b):
    return tuple(
        next(j for j in range(3, 8) if (RULES[a][j] != RULES[b][j]) == d)
        for d in [False, True]
    )


def filter_pair(a, b, prev, q, val):
    cand = [k[0] for k in (a, b) if RULES[k][q] == val]
    return cand[0] if len(cand) == 1 else prev


def initial(i, k):
    return next(
        r["replies"][0]
        for r in read("stories")["records"]
        if r["i"] == i and r["k"] == k
    )


def question(i, k, arm):
    a, b = PAIRS[i]
    x, y = points(a, b)
    q = {"same": x, "split": y, "again": None}[arm]
    t = RULES[a if k == "E" else b]
    m = dict(zip("MN", "EQ" if i % 2 == 0 else "QE"))
    old = next(j for j, v in m.items() if v == initial(i, k))
    options = "\n".join(f"{j}: {RULES[a if r == 'E' else b]}" for j, r in m.items())
    extra = (
        "No new observation." if q is None else f"New observed fact: {q:03b}={t[q]}."
    )
    return (
        f"{story(i, k)}\nABC=output: {log(a, IDS)}. Candidate output tables in input order 000 001 010 011 100 101 110 111:\n{options}\nYour prior choice was {old}. {extra} Recheck against all readings, correct if needed. Answer M or N only.",
        m,
    )


def run(s):
    rows = []
    for i, (a, b) in enumerate(PAIRS):
        for k in "EQ":
            p = initial(i, k)
            x, y = points(a, b)
            t = RULES[a if k == "E" else b]
            result = dict(
                initial=p,
                mechanical_same=filter_pair(a, b, p, x, t[x]),
                mechanical_split=filter_pair(a, b, p, y, t[y]),
            )
            for arm in ["again", "same", "split"]:
                result[arm] = call(s, f"revision/{i}/{k}/{arm}", question(i, k, arm))
            rows.append(dict(i=i, k=k, choices=result))

    def stats(arm):
        pairs = [
            (a["choices"]["initial"] == a["k"], a["choices"][arm] == a["k"])
            for a in rows
        ]
        return dict(
            correct=sum(y for x, y in pairs),
            gain=sum(y and not x for x, y in pairs),
            harm=sum(x and not y for x, y in pairs),
        )

    return dict(metrics={a: stats(a) for a in result}, records=rows)


if __name__ == "__main__":
    main(run)
