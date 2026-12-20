from relay import main
from random import Random
from split_ledger import worlds, prompt, notes
from split_pair import PAIRS, compat

LABELS = "ABCDEFGHI"


def orders(h):
    a = [v for v in PAIRS if v != h]
    Random("menu/" + h).shuffle(a)
    return a, a[::-1]


def select(a, t):
    return a[LABELS.index(t)] if t else None


def choose(s, key, msg, a):
    labels = LABELS[: len(a)]
    menu = " ".join(k + "=" + v for k, v in zip(labels, a, strict=True))
    t = s.query(
        "26b",
        key,
        msg + menu + ". Only the option letter.",
        "json",
        12,
        labels=labels,
        wide_menu=True,
    )
    return select(a, t)


def run(s):
    rows = []
    for i, (h, o) in enumerate(worlds()):
        p, n = notes(h, o)
        for a, b in dict(blank=[], true=p, false=n).items():
            hint = "Clerk rules out " + " and ".join(b) + ". " if b else ""
            menus = orders(h)
            pair = [
                choose(s, f"{i}/{a}/{j}", prompt(h, o) + hint, m)
                for j, m in enumerate(menus)
            ]
            rows.append(
                dict(
                    h=h,
                    a=a,
                    pair=pair,
                    b=b,
                    ok=[v in compat(o) for v in pair],
                    first=sum(m[0] == v for m, v in zip(menus, pair)),
                    ban=sum(v in b for v in pair),
                )
            )

    def stats(rs):
        return dict(
            ok=list(map(sum, zip(*(r["ok"] for r in rs)))),
            first=sum(r["first"] for r in rs),
            ban=sum(r["ban"] for r in rs),
            stable=sum(u == v and u is not None for u, v in (r["pair"] for r in rs)),
            missing=sum(r["pair"].count(None) for r in rs),
        )

    return dict(
        metrics={
            a: stats([r for r in rows if r["a"] == a])
            for a in ["blank", "true", "false"]
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
