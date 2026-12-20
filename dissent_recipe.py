from relay import main
from random import Random
from dissent_neighbors import RULE, CELLS, loss, message, decode, avg

TRAIN = (0, 7, 9, 14)
TEST = [j for j in range(16) if j not in TRAIN]
OPS = {
    0: "reported site",
    1: "same row in block, other column",
    4: "same column in block, other row",
    5: "diagonal in block",
    2: "jump two columns",
    8: "jump two rows",
    10: "jump two rows and two columns",
}


def book(i):
    v = list(OPS)
    Random(f"recipe/{i}").shuffle(v)
    return dict(zip("ABCDEFG", v, strict=True))


def execute(h, ops):
    return [h ^ v for v in ops]


def parse(raw, b):
    return [b[t] for t in raw.replace(",", " ").split()[:2] if t in b]


def compact(raw, b):
    return (
        [b[t] for t in raw]
        if len(raw) == 2 and all(t in b for t in raw)
        else parse(raw, b)
    )


def examples(ids):
    return " ".join(f"{CELLS[j]}->{CELLS[j ^ 1]},{CELLS[j ^ 4]}" for j in ids)


def trial(s, i):
    b = book(i)
    ex = examples(list(TRAIN[i % 4 :]) + list(TRAIN[: i % 4]))
    msg = (
        "Output two letters separated by one space only. Choose reusable tests for a suspected fault (single cell, entire row, column or 2x2 block) on a 4x4 grid. "
        + "; ".join(f"{a}={OPS[v]}" for a, v in b.items())
    )
    raw = {
        a: s.query("26b", f"{i}/{a}", msg + ". " + n + " Two letters only.", "note", 12)
        for a, n in dict(
            solo="", installer=RULE, examples="Ideal report->tests: " + ex
        ).items()
    }
    plans = {a: parse(v, b) for a, v in raw.items()}
    alternate = {a: compact(v, b) for a, v in raw.items()}
    note = s.query(
        "26b",
        f"{i}/write",
        "Write just one short rule under 15 words for mapping a report to two tests. 4x4 grid, rows ABCD, columns 1234, 2x2 blocks. Examples "
        + ex,
        "note",
        48,
    )
    ids = [TEST[(2 * i + j) % len(TEST)] for j in range(2)]
    memo = [
        decode(
            s.query(
                "26b",
                f"{i}/read/{h}",
                message(h) + " Saved note: " + note + " Output only two cells.",
                "note",
                16,
            )
        )
        for h in ids
    ]
    return dict(
        i=i,
        plans=plans,
        alternate=alternate,
        note=note,
        ids=ids,
        memo=memo,
        loss={a: avg(loss(h, execute(h, p)) for h in TEST) for a, p in plans.items()},
        paired={a: avg(loss(h, execute(h, p)) for h in ids) for a, p in plans.items()}
        | dict(memo=avg(loss(h, q) for h, q in zip(ids, memo, strict=True))),
    )


def run(s):
    rows = [trial(s, i) for i in range(8)]
    return dict(
        sensitivity={
            a: avg(loss(h, execute(h, r["alternate"][a])) for r in rows for h in TEST)
            for a in rows[0]["plans"]
        },
        metrics={
            a: dict(
                error=avg(r["loss"][a] for r in rows),
                exact=sum(set(r["plans"][a]) == {1, 4} for r in rows),
                invalid=sum(len(r["plans"][a]) != 2 for r in rows),
            )
            for a in rows[0]["plans"]
        },
        paired={a: avg(t["paired"][a] for t in rows) for a in rows[0]["paired"]},
        notes=len({r["note"] for r in rows if r["note"]}),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
