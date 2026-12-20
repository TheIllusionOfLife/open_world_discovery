from random import Random
from itertools import product
from functools import cache
import re
from probe_design import avg
from relay import main

ROWS = [f"{i:03b}" for i in range(8)]


def truth(row):
    sent, seen, want = map(int, row)
    return str(want if sent == seen else 1 - want)


KEY = {r: truth(r) for r in ROWS}


def split(i):
    rng = Random(f"bit/{i}")
    train = sum([rng.sample([r for r in ROWS if KEY[r] == b], 2) for b in "01"], [])
    test = [r for r in ROWS if r not in train]
    rng.shuffle(test)
    return train, test


@cache
def exact(bits):
    # The per-wire triple (calibration input, reading, desired output)
    # bijects with (calibration input, inversion flag, desired output).
    return (
        sum(
            all(bits[i] == KEY[ROWS[i]] for i in ids)
            for ids in product(range(8), repeat=4)
        )
        / 4096
    )


def board(rule):
    return exact(tuple(rule.get(r, "?") for r in ROWS))


def compile_rule(s, i, a, train, order):
    examples = ""
    if a != "bare":
        labels = train[2:] + train[:2] if a == "wrong" else train
        examples = "Recorded solutions: " + " ".join(
            r + "->" + KEY[t] for r, t in zip(train, labels, strict=True)
        )
    hint = (
        "Repair tip: if the calibration sent and read bits differ, send the opposite of the desired bit. Otherwise send the desired bit."
        if a == "repair"
        else ""
    )
    msg = f"""Data only, no explanation. Each independent wire either always inverts or always passes through. Each triple gives calibration command, actual reading, desired output. Compute the command needed for that output. {examples} {hint}
Rows in order: {" ".join(order)}
Output exactly eight binary digits in that order."""
    text = "".join(s.query("26b", f"{i}/{a}", msg, "note", 24).split())
    return dict(zip(order, text, strict=True)) if re.fullmatch("[01]{8}", text) else {}


def run(s):
    records = []
    for i in range(16):
        train, test = split(i)
        order = Random(f"order/{i}").sample(ROWS, 8)
        copy = {r: r[2] for r in ROWS}
        rules = dict(copy=copy, memory=copy | {r: KEY[r] for r in train})
        for a in ("bare", "examples", "wrong", "repair"):
            rules[a] = compile_rule(s, i, a, train, order)
        records.append(dict(train=train, test=test, order=order, rules=rules))
    metrics = {}
    for a in rules:
        ts = [r["rules"][a] for r in records]
        metrics[a] = dict(
            invalid=ts.count({}),
            complete=ts.count(KEY),
            board=avg(map(board, ts)),
            **{
                k: avg(
                    int(r["rules"][a].get(t) == KEY[t]) for r in records for t in r[k]
                )
                for k in ("train", "test")
            },
        )
    return dict(metrics=metrics, records=records)


if __name__ == "__main__":
    main(run)
