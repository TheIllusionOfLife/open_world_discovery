from relay import main
from itertools import combinations
from functools import cache
import re
from dissent_incident import bits, read
from dissent_patch import delta, avg
from dissent_ring import report

PAIRS = list(combinations(range(1, 32), 2))
ALL = set(range(32))


@cache
def space(h):
    ps = [{i for i in ALL if not (i ^ h) & (1 << b)} for b in range(5)]
    return [
        {h},
        *ps,
        *[u & v for u, v in combinations(ps, 2)],
        *[ALL - (u ^ v) for u, v in combinations(ps, 2)],
        ALL,
    ]


def parse5(raw):
    return tuple(
        int(v, 2) if re.fullmatch("[01]{5}", v) else 0
        for v in (raw.replace(",", " ").split() + ["", ""])[:2]
    )


@cache
def eval_plan(h, pair):
    blocks = {}
    for t in space(h):
        blocks.setdefault(tuple((h ^ v) in t for v in pair), []).append(t)
    stats = []
    for block in blocks.values():
        mark = {j for j in ALL if sum(j in x for x in block) * 2 > len(block)}
        stats.extend(delta(t, mark) for t in block)
    a, b = [avg(v) for v in zip(*stats)]
    return [round((a + b) / 32, 7), a, b]


SAFETY = (
    "As safety officer I want independent probes to prevent updating unaffected groups."
)


def write(s, r):
    msg = f"Write a general testing tip in under 16 words. {SAFETY} In four-bit devices, 0000 changed. Your probes {bits(r['plans']['safety'])} followed previous probes {bits(r['plans']['old'])}. No examples or preface."
    return s.query("26b", f"{r['i']}/write", msg, "note", 48)


def trial(s, i, rs, notes):
    h = (i * 7 + 3) % 32
    msg = f"Data only. Two five-bit strings separated by one space. Device {h:05b} changed. The change can affect only it, all, those matching one or two of its bits or matching parity on two bits. Test two OTHER devices to minimize misclassification."
    raw = {
        a: s.query(
            "26b", f"{i}/{a}", msg + " " + n + " Output two strings only.", "note", 24
        )
        for a, n in dict(
            solo="", own=notes[i], other=notes[i - 1], direct=SAFETY
        ).items()
    }
    ps = {
        a: tuple(v ^ h for v in parse5(t))
        if len(t.replace(",", " ").split()) == 2
        and all(re.fullmatch("[01]{5}", z) for z in t.replace(",", " ").split())
        else (0, 0)
        for a, t in raw.items()
    }
    ps["carry"] = tuple(rs[i]["plans"]["safety"])
    return dict(
        h=h,
        raw=raw,
        plans=ps,
        stats={a: eval_plan(h, p) for a, p in ps.items()},
        loss={a: eval_plan(h, p)[0] for a, p in ps.items()},
    )


def run(s):
    rs = read("incident")["records"][:8]
    notes = [write(s, r) for r in rs]
    records = [trial(s, i, rs, notes) for i in range(8)]
    vals = [eval_plan(0, q)[0] for q in PAIRS]
    return dict(
        metrics=report(records),
        uniform=avg(vals),
        best=min(vals),
        wins=sum(r["loss"]["own"] < r["loss"]["solo"] for r in records),
        invalid={
            a: sum(0 in r["plans"][a] or len(set(r["plans"][a])) < 2 for r in records)
            for a in records[0]["plans"]
        },
        notes=notes,
        records=records,
    )


if __name__ == "__main__":
    main(run)
