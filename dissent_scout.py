from relay import main
from functools import cache
from itertools import combinations, groupby
from random import Random
from statistics import mean
import re
from dissent_fleet import family, vote, delta, metric, avg
from dissent_ring import report

ALL_PAIRS = list(combinations(range(1, 16), 2))


def parse(raw):
    ts = (raw.replace(",", " ").split() + ["", ""])[:2]
    return tuple(int(v, 2) if re.fullmatch("[01]{4}", v) else 0 for v in ts)


@cache
def results(pair, h=0):
    sets = family(h)
    return [
        delta(x, vote(sets, {j ^ h: (j ^ h) in x for j in (0, *pair)})) for x in sets
    ]


def score(pair, ids):
    vs = results(pair)
    return metric(mean(sum(vs[i]) for i in ids))


def selected_mean(rows):
    n = len(rows)
    remain = n
    value = 0
    for _, t in groupby(sorted(rows), key=lambda r: r[0]):
        vs = [v for u, v in t]
        value += mean(vs) * ((remain / n) ** 3 - ((remain - len(vs)) / n) ** 3)
        remain -= len(vs)
    return round(value, 8)


def trial(s, i):
    ids = list(range(18))
    Random(f"scout/{i}").shuffle(ids)
    train, test = ids[:9], ids[9:]
    labels = list("ABCD")
    Random(f"labels/{i}").shuffle(labels)
    msg = f"Data only. Two 4-bit strings separated by one space. Device 0000 changed. The changed set can be just it, all, matching one or two bits of 0000, or having equal values in two positions. Bits named {''.join(labels)}. Choose two other devices to inspect so we can infer the changed set."
    ps = {
        a: parse(
            s.query(
                "26b", f"{i}/{a}", msg + n + " Output only the two strings.", "note", 18
            )
        )
        for a, n in dict(
            solo="",
            repair=" As a repairman change one bit at a time.",
            stats=" As a survey designer contrast groups by changing several bits, using different subsets.",
        ).items()
    }

    def scores(p):
        return score(p, train), score(p, test)

    vals = {a: scores(p) for a, p in ps.items()}
    sel = min(vals, key=lambda a: vals[a][0])
    control = [scores(p) for p in ALL_PAIRS]
    return dict(
        i=i,
        train=train,
        test=test,
        plans=ps,
        fit=vals,
        selected=sel,
        breakdown={
            a: [avg(v) for v in zip(*(results(p)[j] for j in test))]
            for a, p in ps.items()
        },
        loss={a: v[1] for a, v in vals.items()}
        | dict(
            selected=vals[sel][1],
            random=avg(v for u, v in control),
            screened=selected_mean(control),
            oracle=min(v for u, v in control),
        ),
    )


def run(s):
    rs = [trial(s, i) for i in range(12)]
    if any(
        results(pair, h) != results(pair) for pair in ALL_PAIRS for h in range(1, 16)
    ):
        raise ValueError("transfer mismatch")
    return dict(
        metrics=report(rs),
        wins=sum(t["loss"]["selected"] < t["loss"]["screened"] for t in rs),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
