"""Transfer archived equations to UCI Concrete Slump Test (Yeh, CC BY 4.0)."""

import csv
import json
import math
from functools import cache
from hashlib import sha256
from pathlib import Path
from statistics import mean

import shake_audit
from shake_holdout import choices
from shake_lab import BLOCKS, data, feature, mix, residual, split
from shake_withdraw import ARMS

TABLE = Path(__file__).parent / "evidence/slump_test.csv"


def parse(values):
    if len(values) != 11 or not all(map(math.isfinite, values)):
        raise ValueError("missing or invalid data")
    return (*values[1:8], 28, values[-1])


@cache
def source_keys():
    return set(map(mix, data()))


def distance(row):
    return min(
        max(abs(a - b) for a, b in zip(row[:7], key, strict=True))
        for key in source_keys()
    )


def external(radius=10):
    if (
        sha256(TABLE.read_bytes()).hexdigest()
        != "6745397c9c9d9aa37c59c554d6d866f7975decddeb3a140a485b0862fca11d70"
    ):
        raise ValueError("unexpected external table")
    with TABLE.open() as f:
        rows = [parse(list(map(float, row))) for row in list(csv.reader(f))[1:]]
    if len(rows) != 103 or len(set(map(mix, rows))) != 103:
        raise ValueError("missing or repeated mix")
    return [r for r in rows if distance(r) > radius]


def predict(train, queries, expr):
    inputs = [r[:8] for r in (*train, *queries)]
    columns = [
        [1.0] * len(inputs),
        *zip(*inputs),
        [math.log1p(r[7]) for r in inputs],
        [feature(expr, r) for r in inputs],
    ]
    y = [r[-1] for r in train] + [0.0] * len(queries)
    return [round(-e, 8) for e in residual(y, columns, len(train))[len(train) :]]


def compare(losses):
    # Each matrix is history by mix. Reduce across mixes before averaging histories.
    def scores(matrix, omit=None):
        return [
            math.sqrt(mean(v for j, v in enumerate(row) if j != omit)) for row in matrix
        ]

    def contrast(x, y):
        return [a - b for a, b in zip(x, y, strict=True)]

    full = {k: scores(v) for k, v in losses.items()}
    anchor = losses["personal"]
    n = len(anchor[0])
    omitted = [scores(anchor, j) for j in range(n)]
    report = {}
    for name, matrix in losses.items():
        if name == "personal":
            continue
        gains = contrast(full[name], full["personal"])
        leave = [mean(contrast(scores(matrix, j), omitted[j])) for j in range(n)]
        wins = sum(
            mean(a) > mean(b) for a, b in zip(zip(*matrix), zip(*anchor), strict=True)
        )
        report[name] = dict(
            gain=mean(gains),
            paired=gains,
            mix_wins=wins,
            below_half=wins < n / 2,
            omit_one=[min(leave), max(leave)],
        )
    return dict(
        rows=n,
        rmse={k: mean(v) for k, v in full.items()},
        by_history=full,
        comparisons=report,
    )


def evaluate(rows, paths):
    return compare(
        {
            arm: [
                [
                    (r[-1] - value) ** 2
                    for r, value in zip(
                        rows, predict(split(i)[0], rows, expressions[i]), strict=True
                    )
                ]
                for i in BLOCKS
            ]
            for arm, expressions in paths.items()
        }
    )


def passed(gains):
    return min(gains["continue"], gains["other"]) >= 0.05 and gains["reference"] > 0


def run():
    paths = choices()
    _, logs = shake_audit.ledger()
    for arm in ARMS:
        rebuilt = [shake_audit.rebuild(logs, i, arm)["best"] for i in BLOCKS]
        shake_audit.check(arm, rebuilt, paths[arm])
    original = split(0)[2]
    if not all(split(i)[2] == original for i in BLOCKS):
        raise ValueError("different source holdouts")
    primary = evaluate(external(), paths)
    gains = {k: v["gain"] for k, v in primary["comparisons"].items()}
    return dict(
        outcome="positive" if passed(gains) else "negative",
        missing_by_reason=dict(malformed=0, unavailable_formula=0),
        excluded_overlap=103 - primary["rows"],
        primary=primary,
        radius20=evaluate(external(20), paths),
        source28=evaluate([r for r in original if r[7] == 28], paths),
        source_all=evaluate(original, paths),
        expressions=paths,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
