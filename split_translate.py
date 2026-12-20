from relay import main
from split_guard import worlds, evidence, L, ask, audit, decode
from split_pair import compat, avg, PAIRS


def names(h, o):
    p = evidence(h, o)[1]
    return L[p.index("0")], max(
        L, key=lambda c: sum(c in v for v in compat(o) if v != h)
    )


def rate(h, o, c):
    bad = evidence(h, o)[0]
    return avg(
        v in compat(o) for v in PAIRS if v not in [bad, h] and (not c or c not in v)
    )


def run(s):
    rs = []
    for i, (h, o) in enumerate(worlds()):
        bad, p, b, k, _ = evidence(h, o)
        good, wrong = names(h, o)
        for a, c in dict(copy=None, true=good, false=wrong).items():
            hint = f"Repair tech: {bad} failed at {b}. Preserve lit {p}." + (
                f" Wire {c} was off then so exclude {c}."
                if c
                else f" Check the lit reading {p} again."
            )
            t = ask(s, f"{i}/{a}", h, {p: 1, b: 0, k: 0}, hint)
            rs.append(
                dict(h=h, a=a, t=t, c=c, score=audit(h, o, t), rate=rate(h, o, c))
            )

    def stats(rows):
        return dict(
            counts=list(map(sum, zip(*(r["score"] for r in rows)))),
            rate=avg(r["rate"] for r in rows),
            invalid=sum(not decode(r["t"]) for r in rows),
            disobey=sum(bool(r["c"] and r["c"] in r["t"][:2]) for r in rows),
        )

    return dict(
        metrics={
            a: stats([r for r in rs if r["a"] == a]) for a in ("copy", "true", "false")
        },
        records=rs,
    )


if __name__ == "__main__":
    main(run)
