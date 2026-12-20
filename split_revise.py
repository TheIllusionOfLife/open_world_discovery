from relay import main
from split_author import ask, make, data, DEV, parse, choices, avg, error
from split_select import evaluate
from split_pair import read


def delta(e, rs):
    z = [error("D", r) - error(e, r) for r in rs]
    return avg(max(t, 0) for t in z), avg(max(-t, 0) for t in z)


def notes(g, b):
    def text(x, y):
        return f"Gain {x:.3f}, harm {y:.3f}."

    return dict(
        self="No report.", harm=f"Harm {b:.3f}.", true=text(g, b), false=text(b, g)
    )


def keep(e, t):
    return t if parse(t) else e


def seeds():
    a = read("author")["arms"]
    return [
        e
        for k in ("solo", "guard", "user")
        for e in list(dict.fromkeys(t for t in a[k] if parse(t)))[:2]
    ]


def run(s):
    dev = sum(read("author")["records"].values(), [])
    rows = []
    for i, e in enumerate(seeds()):
        g, b = delta(e, dev)
        edits = {}
        for a, n in notes(g, b).items():
            t = ask(
                s,
                f"{i}/{a}",
                i,
                f"Revise your previous score {e}. Auditor: versus D, average error points saved (gain) or added (harm). {n} Improve net savings.",
            )
            edits[a] = t
        rows.append(
            dict(
                initial=e,
                delta=[g, b],
                edits=edits,
                forms=dict(initial=e, **{a: keep(e, t) for a, t in edits.items()}),
            )
        )
    test = {k: [make(data(k, 4), f"split/{k}/4/{i}") for i in range(64)] for k in DEV}
    rs = sum(test.values(), [])
    for r in rows:
        r["scores"] = {a: evaluate(e, rs) for a, e in r["forms"].items()}

    def stats(a):
        return dict(
            score=list(map(avg, zip(*(r["scores"][a] for r in rows)))),
            invalid=sum(not parse(r["edits"].get(a, r["initial"])) for r in rows),
            changed=sum(
                any(choices(r["initial"], x) != choices(r["forms"][a], x) for x in rs)
                for r in rows
            ),
        )

    return dict(
        metrics={a: stats(a) for a in rows[0]["forms"]}, records=rows, test=test
    )


if __name__ == "__main__":
    main(run)
