from relay import main
from split_pair import PAIRS, L, ask, compat, decode, grade, avg


def point(h):
    return "".join(str(int(c in h)) for c in L)


def panels():
    for i, h in enumerate(PAIRS):
        z = [c for c in L if c not in h]
        c = z.pop(i % 3)
        b = "".join(sorted(h[0] + z[0]))
        yield h, {point(L.replace(c, "")): 1, point(b): 0, point(h[1] + z[1]): 0}, b, c


def auto(h, o, t):
    z = decode(t)
    return bool(z and grade(h, o, z[0] + " " + point(z[0])) == "pass")


def run(s):
    rs = []
    for i, (h, o, b, c) in enumerate(panels()):
        p = next(iter(o))
        for a in ("copy", "true", "both"):
            msg = f"Repair tech: {b} failed at {point(b)}. Preserve lit {p}. "
            msg += (
                f"Check the lit reading {p} again."
                if a == "copy"
                else f"Wire {c} was off then so exclude {c}."
            )
            if a == "both":
                msg += (
                    " Test exactly the two switches in your new pair. All others off."
                )
            t = ask(s, f"{i}/{a}", h, o, msg)
            rs.append(
                dict(
                    h=h,
                    obs=o,
                    a=a,
                    t=t,
                    g=grade(h, o, t),
                    auto=auto(h, o, t),
                    null=avg(
                        v in compat(o)
                        for v in PAIRS
                        if v not in (b, h) and (a == "copy" or c not in v)
                    ),
                )
            )

    def metrics(rows):
        return dict(
            joint=sum(r["g"] == "pass" for r in rows),
            auto=sum(r["auto"] for r in rows),
            invalid=sum(r["g"] == "invalid" for r in rows),
            null=avg(r["null"] for r in rows),
        )

    return dict(
        metrics={
            a: metrics([r for r in rs if r["a"] == a]) for a in ("copy", "true", "both")
        },
        records=rs,
    )


if __name__ == "__main__":
    main(run)
