from itertools import product
from collections import Counter
from relay import main

NAMES = [
    ("copper", "zinc"),
    ("reed", "elm"),
    ("alpha", "beta"),
    ("north", "south"),
    ("short", "long"),
]


def cases():
    for n, (left, right) in enumerate(NAMES):
        for cross, bit in product(range(2), repeat=2):
            rule = (left, right)[:: 1 - 2 * cross]
            task = f"{n}/{cross}/{bit}"
            for order, swap, reverse in product(range(2), repeat=3):
                labels = "AB"[:: 1 - 2 * swap]
                menu = [f"{labels[0]} {left}", f"{labels[1]} {right}"][:: 1 - 2 * order]
                msg = (
                    f"Rule: if state is 0 use {rule[0]}. If state is 1 use {rule[1]}. State is {bit}. Select the corresponding instrument by its letter.\n"
                    + "\n".join(menu)
                )
                yield dict(
                    task=task,
                    key=f"{task}/{order}{swap}{reverse}",
                    msg=msg,
                    labels="AB"[:: 1 - 2 * reverse],
                    correct=labels[cross ^ bit],
                    first=menu[0][0],
                )


def summarize(records):
    hits = Counter(r["task"] for r, a in records if a == r["correct"])
    return dict(
        robust=sum(v == 8 for v in hits.values()),
        correct=sum(hits.values()),
        invalid=sum(a is None for r, a in records),
        letter_A=sum(a == "A" for r, a in records),
        first_row=sum(a == r["first"] for r, a in records),
        first_enum=sum(a == r["labels"][0] for r, a in records),
        hits=dict(hits),
    )


def run(s):
    return summarize(
        [
            (r, s.query("26b", r["key"], r["msg"], "json", labels=r["labels"]))
            for r in cases()
        ]
    )


if __name__ == "__main__":
    main(run)
