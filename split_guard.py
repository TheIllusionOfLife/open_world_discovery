from relay import main
from split_pair import f, ask, grade, decode, L
from split_ledger import notes, worlds


def evidence(h, o):
    bad, other = notes(h, o)[0]

    def point(z):
        return "".join(str(int(i in z)) for i in L)

    return (
        bad,
        next(x for x in o if o[x]),
        point(bad),
        point(other),
        next(x for x in o if x.count("1") == 1),
    )


def audit(h, o, t):
    z = decode(t)
    if not z:
        return [False] * 4
    a, x = z
    fail = evidence(h, o)[2]
    g = grade(h, o, t)
    return [
        f(a, fail) == 0,
        any(f(a, x) != o[x] for x in o if x != fail),
        g in ("pass", "same reading"),
        g == "pass",
    ]


def run(s):
    rs = []
    for i, (h, o) in enumerate(worlds()):
        bad, p, b, k, e = evidence(h, o)
        for a, v in dict(failure=None, easy=e, guard=k).items():
            log = {p: 1, b: 0}
            if v:
                log[v] = 0
            hint = f"Repair tech: {bad} failed at {b}. Fix it." + (
                f" Preserve its success at {v}." if v else ""
            )
            t = ask(s, f"{i}/{a}", h, log, hint)
            rs.append(dict(h=h, a=a, observed=log, t=t, score=audit(h, o, t)))
    return dict(
        metrics={
            a: list(map(sum, zip(*(r["score"] for r in rs if r["a"] == a))))
            for a in ("failure", "easy", "guard")
        },
        invalid=sum(not decode(r["t"]) for r in rs),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
