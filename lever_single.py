from muse_session import main
from lever_branch import read
from lever_execute import FLAGS, task, answer, parse
from collections import Counter


def unit(f, j):
    p, order, keys = task(FLAGS[f])
    row = order.index(j)
    lines = p.splitlines()
    return lines[0].replace(
        "In displayed order, exactly eight pairs separated by spaces.",
        "Exactly one pair.",
    ) + "\n" + lines[row + 1], keys[row]


def kind(raw, key):
    v = parse(raw, 1, "ABC", 2)[0]
    if v is None:
        return "invalid"
    if v == key:
        return "both"
    if v[0] == key[0]:
        return "first"
    if v[1] == key[1]:
        return "second"
    return "neither"


def pairs(v):
    return sum(v[i] and v[i + 3] for i in range(3))


def run(s):
    base = read("execute")["records"]
    rows = []
    for f in range(0, 8, 2):
        for j in range(8):
            p, k = unit(f, j)
            z = s.ask("gemma", f"single/{f}/{j}", p, 192, 90, think=False)
            rows.append(
                dict(
                    f=f,
                    j=j,
                    expected=k,
                    kind=kind(answer(z), k),
                    batch=base[f]["hits"][j],
                )
            )
    hits = [r["kind"] == "both" for r in rows]
    return dict(
        metrics=dict(
            kinds=Counter(r["kind"] for r in rows),
            batch=sum(r["batch"] for r in rows),
            stable=sum(all(hits[i::8]) for i in range(8)),
            pairs=sum(pairs(hits[i : i + 8]) for i in range(0, 32, 8)),
            gain=sum(a and not r["batch"] for a, r in zip(hits, rows)),
            harm=sum(not a and r["batch"] for a, r in zip(hits, rows)),
        ),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
