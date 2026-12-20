from itertools import combinations
from random import Random
import re
from probe_rewire import read
from probe_compile import KEY, ROWS, board, avg
from relay import main


def patch(old, ids):
    return old | {r: KEY[r] for r in ids}


def changes(old, new, ids):
    other = [r for r in ROWS if r not in ids]
    d = [int(new[r] == KEY[r]) - int(old[r] == KEY[r]) for r in other]
    return d.count(1), d.count(-1)


def select(raw, order):
    x = "".join(raw.split())
    labels = "ABCDEFGH"
    if len(x) == 2 and len(set(x)) == 2 and set(x) <= set(labels):
        return [order[labels.index(c)] for c in x]
    return None


def episode(s, i, old):
    order = Random(f"review/{i}").sample(ROWS, 8)
    info = " ".join(
        f"{a}:{r}->{old[r]}" for a, r in zip("ABCDEFGH", order, strict=True)
    )
    msg = (
        "A wire always passes or always inverts. Triple = calibration input, reading, desired output. Arrow gives proposed next command. "
        + info
    )
    raw = s.query(
        "26b",
        f"{i}/choose",
        "No explanation. "
        + msg
        + " Choose two rows most likely incorrect to inspect. Only two letters.",
        "note",
        16,
    )
    ids = select(raw, order)
    inspected = dict(
        random=Random(f"memory/{i}").sample(ROWS, 2),
        audit=sorted(order, key=lambda r: old[r] == KEY[r])[:2],
        self=ids or order[:2],
    )
    trials = {}
    for a, js in inspected.items():
        note = " ".join(f"{r}->{KEY[r]}" for r in js)
        p = (
            "No explanation. "
            + msg
            + " Verified corrections: "
            + note
            + ". Return the corrected table as eight bits in order A to H, no spaces."
        )
        text = "".join(s.query("26b", f"{i}/{a}", p, "note", 24).split())
        ok = bool(re.fullmatch("[01]{8}", text))
        new = dict(zip(order, text, strict=True)) if ok else old
        repaired, broken = changes(old, new, js)
        trials[a] = dict(
            ids=js,
            found=sum(old[r] != KEY[r] for r in js),
            rewrite=board(new),
            local=board(patch(old, js)),
            repaired=repaired,
            broken=broken,
            invalid=not ok,
            new=new,
        )
    ps = [board(patch(old, p)) for p in combinations(ROWS, 2)]
    return dict(
        i=i,
        base=board(old),
        selection_invalid=ids is None,
        uniform=avg(ps),
        best=max(ps),
        trials=trials,
    )


def run(s):
    rows = [
        episode(s, i, r["rules"]["bare"])
        for i, r in enumerate(read("compile")["records"])
    ]
    metrics = {}
    for a in rows[0]["trials"]:
        ts = [r["trials"][a] for r in rows]
        metrics[a] = {
            k: (avg if k in ("local", "rewrite") else sum)(t[k] for t in ts)
            for k in ("found", "rewrite", "local", "repaired", "broken", "invalid")
        }
    return dict(
        metrics=metrics,
        baseline={
            k: avg(t[k] for t in rows)
            for k in ("base", "uniform", "best", "selection_invalid")
        },
        records=rows,
    )


if __name__ == "__main__":
    main(run)
