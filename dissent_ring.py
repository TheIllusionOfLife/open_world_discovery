from relay import main
from probe_design import ABC, avg


def fault(c, n):
    return {(c + j - n // 2) % 12 for j in range(n)}


def worlds(c, p):
    return [
        (q / 3, fault(a, n))
        for a, q in ((c, p), ((c + 4) % 12, 1 - p))
        for n in (1, 3, 5)
    ]


def repair(w):
    return {
        j
        for j in range(12)
        if sum(a for a, x in w if j in x) > sum(a for a, x in w if j not in x) + 1e-10
    }


def observe(w, qs, x):
    return [(a, z) for a, z in w if all((j in z) == (j in x) for j in qs)]


def costs(w, qs):
    return [len(repair(observe(w, qs, x)) ^ x) for a, x in w]


def risk(w, qs):
    return round(sum(a * t for (a, x), t in zip(w, costs(w, qs), strict=True)), 8)


def report(rs, key="loss"):
    return {a: avg(t[key][a] for t in rs) for a in rs[0][key]}


def menu(s, key, msg, opts):
    table = " ".join(f"{a}={v}" for a, v in zip(ABC, opts, strict=True))
    raw = s.query(
        "26b", key, msg + " " + table + ". One letter A, B or C only.", "note", 8
    )
    return ABC.index(raw) if raw in tuple(ABC) else None


def instruction(msg, retry):
    return "Answer with one letter only. Do not explain. " + msg if retry else msg


def episode(s, c, p, i, retry=False):
    w = worlds(c, p)
    js = [c, (c + 4) % 12, (c + 2) % 12]
    j = i % 3
    opts = js[j:] + js[:j]
    b = (c + 4) % 12
    msg = f"Ring 0..11. A contiguous fault has equal chance of length 1,3,5. Center {c} (reported, probability {p}) or {b} (otherwise). Inspect one site to minimize expected wrong repairs over all sites."
    table = (
        " Possible outcomes for each site in order of center then length: "
        + " ".join(f"{t}=" + "".join(str(int(t in x)) for a, x in w) for t in opts)
    )
    raw = {
        a: menu(
            s,
            ("retry/" if retry else "") + f"{i}/{a}",
            instruction(msg + n, retry),
            opts,
        )
        for a, n in dict(
            solo="",
            crew=" As mechanic I check the reported center.",
            edge=" As inspector I check where the two faults could overlap.",
            table=table,
        ).items()
    }
    picks = {a: opts[v or 0] for a, v in raw.items()}
    picks.update(center=c, alt=b, edgepoint=js[-1])
    loss = {a: risk(w, [t]) for a, t in picks.items()}
    loss.update(
        none=risk(w, []),
        uniform=avg(risk(w, [t]) for t in opts),
        best=min(risk(w, [t]) for t in range(12)),
    )
    return dict(
        c=c,
        p=p,
        opts=opts,
        raw=raw,
        picks=picks,
        loss=loss,
        miss={a: avg(costs(w, [t])[3:]) for a, t in picks.items()},
    )


def block(s, retry):
    rs = [
        episode(s, c, p, i, retry)
        for i, (p, c) in enumerate(
            (p, c) for p in (0.25, 0.5, 0.75) for c in (0, 3, 7, 11)
        )
    ]
    return dict(metrics=report(rs), miss=report(rs, "miss"), records=rs)


def run(s):
    return dict(first=block(s, False), retry=block(s, True))


if __name__ == "__main__":
    main(run)
