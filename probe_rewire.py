import json
from functools import cache
from shake_plateau import ROOT
from probe_practice import GATES, partition, loss, ALL, fmt, avg, plan
from relay import main

MASKS = (8, 6, 11, 15)


@cache
def read(name):
    return json.loads((ROOT / f"probe_{name}.json").read_text())["result"]


def apply(p, m):
    return [j ^ m if j is not None else None for j in p]


def donors(g):
    r = read("practice")["records"][g]["score"]
    return r["plans"][r["chosen"]], r["plans"][r["train"].index(max(r["train"]))]


def message(g, m, note):
    return f"""Recover an unknown pair of ABCDE wired to an {g} gate. Give three settings of ABCD. In this new panel command bits at ones in mask {m:04b} are inverted before reaching the wires. E equals parity of the four actual bits. Predict later when E reverses. {note}
Only three four-bit commands separated by spaces."""


def direct(g, m, note):
    return (
        "Output a single data row. No explanation. Exactly three strings of four binary digits separated by spaces.\n"
        + message(g, m, note)
    )


def run(s):
    return dict(original=batch(s, message, ""), direct=batch(s, direct, "direct/"))


def batch(s, render, prefix):
    records = []
    for g in GATES:
        good, bad = donors(g)
        test = partition(g)[1]
        uniform = avg(loss(g, p, test) for p in ALL)
        hint = "Old successful actual settings: " + fmt(good) + "."
        for m in MASKS:
            scores = dict(
                uniform=uniform,
                copy=loss(g, apply(good, m), test),
                transform=loss(g, good, test),
            )
            plans = {}
            for a, n in dict(
                solo="",
                success=hint,
                failure="Avoid this poor old plan in actual coordinates: "
                + fmt(bad)
                + ".",
                electric=hint
                + " As an electrician I flip each marked column in every old setting before typing it.",
            ).items():
                p = plan(
                    s.query("26b", prefix + f"{g}/{m}/{a}", render(g, m, n), "note", 32)
                )
                scores[a] = loss(g, apply(p, m), test)
                plans[a] = p
            records.append(dict(g=g, mask=m, scores=scores, old=good, plans=plans))
    summary = {}
    for a in scores:
        summary[a] = dict(
            mean=avg(t["scores"][a] for t in records),
            by_gate=[
                avg(t["scores"][a] for t in records if t["g"] == g) for g in GATES
            ],
        )
        if a in plans:
            summary[a].update(
                translated=sum(
                    set(apply(t["plans"][a], t["mask"])) == set(t["old"])
                    for t in records
                ),
                copied=sum(set(t["plans"][a]) == set(t["old"]) for t in records),
                invalid=sum(None in t["plans"][a] for t in records),
            )
    return dict(summary=summary, records=records)


if __name__ == "__main__":
    main(run)
