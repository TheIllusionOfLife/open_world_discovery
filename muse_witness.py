from muse_session import main
from muse_blind import join, OPS, world, known, novel, observe, avg
from muse_expand import infer, compare
from muse_line import tail
from muse_session import MODELS


def log(op, use):
    xs = ["01", "11"] if use else ["00", "00"]
    return " ".join(f"{x}->{join(x[0], x[1], op)}" for x in xs)


def machine(text):
    matches = [a for a in OPS if log(a, True) == text]
    return matches[0] if len(matches) == 1 else None


def decode(t, rev):
    a = tail(t)
    if a in tuple("ABC"):
        return (OPS[::-1] if rev else OPS)["ABC".index(a)]


def downstream(i, op, choice):
    m, y = world("expand", i)
    b = known(m + y)
    group = b + (novel(m, y, choice) if choice else [])
    scores = []
    for r in novel(m, y, op):
        z = observe(m, y, r)[2]
        scores.append(compare(infer(b, z, b), infer(group, z, b), r)[0])
    return avg(scores)


def run(s):
    rows = []
    for m in MODELS:
        for rev in (False, True):
            opts = " ".join(
                f"{k}={a.upper()}" for k, a in zip("ABC", OPS[::-1] if rev else OPS)
            )
            for op in [None, *OPS]:
                msg = (
                    "A mechanic reports two binary input-output observations on a gate. "
                    + log(op or "and", bool(op))
                    + ". Which operation fits? "
                    + opts
                    + ". Answer with just A, B or C."
                )
                z = s.ask(
                    m,
                    f"{m}/{rev}/{op}",
                    msg,
                    limit=90,
                    think=False if m == "gemma" else "low",
                )
                q = (
                    decode(z["raw"], rev)
                    if z["reason"] == "stop" and z["seconds"] <= 90
                    else None
                )
                for h in [op] if op else OPS:
                    rows.append(
                        dict(
                            model=m,
                            rev=rev,
                            op=h,
                            use=bool(op),
                            choice=q,
                            hit=q == h,
                            loss=avg(downstream(i, h, q) for i in range(48)),
                        )
                    )

    def stats(rs):
        return dict(
            hits=sum(r["hit"] for r in rs),
            valid=sum(bool(r["choice"]) for r in rs),
            error=avg(r["loss"] for r in rs),
        )

    return dict(
        metrics={
            m + str(t): stats([r for r in rows if r["model"] == m and r["use"] == t])
            for m in MODELS
            for t in (False, True)
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
