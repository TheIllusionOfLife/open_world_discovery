from relay import main
from operator import lt, gt
from forge_author import ask, read, parse, value, loss, choices, avg


def valid(e, old):
    return e if parse(e) else old


def example(e, rs):
    i = max(range(len(rs)), key=lambda j: loss(e, rs[j]) - min(rs[j]["e"]))
    t = rs[i]
    return i, choices(e, t)[0], t["e"].index(min(t["e"]))


def note(t, a, b, invert=False):
    def line(j, k):
        return " ".join(f"{x:.3f}" for x in t["x"][j]) + f" error {t['e'][k]:.2f}"

    return (
        " Technician log D C S T: "
        + line(a, b if invert else a)
        + " versus "
        + line(b, a if invert else b)
        + ". Prefer lower error."
    )


def trial(s, i, e, tr, te):
    j, a, b = example(e, tr)
    t = tr[j]
    ns = dict(
        again="",
        real=note(t, a, b),
        reverse=note(t, a, b, True),
        hint=" I inspect failed measurements. Watch for outliers that affect few users.",
    )
    raw = {
        k: ask(s, f"{i}/{k}", i, f"Improve old score {e}." + n) for k, n in ns.items()
    }
    plans = {k: valid(v, e) for k, v in raw.items()} | dict(old=e)
    return dict(
        i=i,
        row=j,
        plans=plans,
        invalid=[a for a, v in raw.items() if not parse(v)],
        demo={k: loss(p, t) for k, p in plans.items()},
        held={k: value(p, te) for k, p in plans.items()},
        gain={
            k: [sum(op(loss(p, r), loss(e, r)) for r in te) for op in (lt, gt)]
            for k, p in plans.items()
        },
    )


def run(s):
    x = read("author")
    rs = [
        trial(s, i, e, x["train"], x["test"]) for i, e in enumerate(x["arms"]["solo"])
    ]
    return dict(
        metrics={
            a: dict(
                error=avg(t["held"][a] for t in rs),
                fixed=sum(t["demo"][a] < t["demo"]["old"] for t in rs),
                invalid=sum(a in t["invalid"] for t in rs),
                changes=list(map(sum, zip(*(t["gain"][a] for t in rs)))),
            )
            for a in rs[0]["plans"]
        },
        records=rs,
    )


if __name__ == "__main__":
    main(run)
