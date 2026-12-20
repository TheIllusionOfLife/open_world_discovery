from relay import main
from dissent_patch import assess, environs, pairs, avg

CELLS = [a + b for a in "ABCD" for b in "1234"]


def decode(v):
    return [
        CELLS.index(t) for t in v.upper().replace(",", " ").split()[:2] if t in CELLS
    ]


def loss(h, qs, mode="vote"):
    return avg(sum(assess(h, qs, p, mode)) for p in environs().values())


RULE = "In the same two-by-two block test its other cell in the same row and its other cell in the same column."


def message(h):
    return f"Output only two cells like A1 D3. No explanation. Rows ABCD columns 1234. Blocks AB or CD crossed with 12 or 34. Fault reported at {CELLS[h]}. It may be absent, isolated, full row, full column or full block. Choose two tests to minimize wrong repairs."


def trial(s, h):
    ps = {}
    for a, n in dict(
        solo="",
        quality="I audit quality. Choose distinct response patterns for the three widespread faults.",
        installer=RULE,
    ).items():
        ps[a] = decode(
            s.query(
                "26b", f"{h}/{a}", message(h) + " " + n + " Two codes only.", "note", 16
            )
        )
    ps["exact"] = [h ^ 1, h ^ 4]
    return dict(
        h=h,
        plans=ps,
        loss={a: loss(h, t) for a, t in ps.items()}
        | dict(uniform=avg(loss(h, t) for t in pairs())),
        local={a: loss(h, t, "local") for a, t in ps.items()},
    )


def run(s):
    rs = [trial(s, h) for h in range(16)]
    return dict(
        metrics={
            a: dict(
                error=avg(t["loss"][a] for t in rs),
                local=avg(t["local"][a] for t in rs),
                exact=sum(set(t["plans"][a]) == set(t["plans"]["exact"]) for t in rs),
                invalid=sum(len(t["plans"][a]) < 2 for t in rs),
            )
            for a in rs[0]["plans"]
        },
        uniform=avg(t["loss"]["uniform"] for t in rs),
        records=rs,
    )


if __name__ == "__main__":
    main(run)
