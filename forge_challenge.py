from relay import main
from forge_scope import signatures, laws, read
from probe_design import ABC, avg
from random import Random


def count(ks, us):
    return sum(i not in ks for i in us)


def cases(qs):
    sig = signatures(qs)
    rows = []
    for v in sorted(set(sig[:8]) & set(sig[8:])):

        def item(j):
            ks = [x[j] for x, t in zip(laws()[:8], sig[:8]) if t == v]
            us = [x[j] for x, t in zip(laws()[8:], sig[8:]) if t == v]
            return dict(
                k=ks,
                u=us,
                found=count(ks, us),
                unique=sum(ks.count(t) == 1 for t in ks),
            )

        table = {j: item(j) for j in range(16) if j not in qs}
        rank = sorted(table, key=lambda j: table[j]["found"])
        opts = [rank[0], rank[6], rank[-1]]
        Random(f"{qs}/{v}").shuffle(opts)
        rows.append(dict(v=v, opts=opts, values=[table[j] for j in opts]))
    return rows


def study(s, a, qs):
    sig = signatures(qs)
    rs = cases(qs)
    for r in rs:

        def prompt(show):
            return " ".join(
                f"{label} known {t['k']} outsider {t['u']}"
                + (f" detected {t['found']}" if show else "")
                for label, t in zip(ABC, r["values"], strict=True)
            )

        raw = {}
        for name, n in dict(
            solo="",
            inspector="As inspector I count outsiders whose output no known candidate predicts.",
            tool="Choose highest detected count.",
        ).items():
            msg = (
                "Answer one letter only. Which test detects most outsider laws? "
                + n
                + " "
                + prompt(name == "tool")
                + " A B or C only."
            )
            raw[name] = s.query("26b", f"{a}/{r['v']}/{name}", msg, "note", 8)
        r["raw"] = raw
        r["picks"] = {
            k: [ABC.index(z) if z in tuple(ABC) else 0] for k, z in raw.items()
        } | dict(
            random=[0, 1, 2],
            best=[max(range(3), key=lambda j: r["values"][j]["found"])],
        )

    def outcome(field, k):
        return sum(avg(r["values"][i][field] for i in r["picks"][k]) for r in rs)

    known = sum(t not in sig[8:] and sig[:8].count(t) == 1 for t in sig[:8])
    found = sum(t not in sig[:8] for t in sig[8:])
    return dict(
        records=rs,
        metrics={
            k: [
                round((found + outcome("found", k)) / 6, 6),
                round((known + outcome("unique", k)) / 8, 6),
            ]
            for k in rs[0]["picks"]
        },
    )


def run(s):
    rows = {a: study(s, a, r["points"]) for a, r in read("scope")["plans"].items()}
    return dict(
        metrics={
            a: list(map(avg, zip(*(t["metrics"][a] for t in rows.values()))))
            for a in rows["code"]["metrics"]
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
