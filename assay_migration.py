"""Selective correction of recommendations transferred across wine types."""

from collections import Counter
import json
from statistics import mean
from assay_goals import (
    COLORS,
    INDEX,
    TESTS as TESTS,
    best,
    matrix,
    score,
    tables,
    gains,
    summarize,
)

TARGETS = (2, 1, 9, 11)


def panels(color):
    return tables(color, TARGETS)


def foreign(color):
    return best(matrix(panels(COLORS[1 - COLORS.index(color)])[0]))


def counts(rows):
    return tuple(tuple(sum(r[t][j] for r in rows) for j in INDEX) for t in INDEX)


def revise(observed, peer, threshold=4):
    return tuple(
        j if row[j] - row[a] >= threshold else a
        for row, j, a in zip(observed, best(observed), peer, strict=True)
    )


def changes(m, peer, policy):
    result = dict(repaired=0, damaged=0, tied=0, kept=0)
    for row, a, b in zip(m, peer, policy, strict=True):
        if a == b:
            result["kept"] += 1
        elif row[a] < row[b]:
            result["repaired"] += 1
        elif row[a] > row[b]:
            result["damaged"] += 1
        else:
            result["tied"] += 1
    return result


def study(color):
    source, train, held = panels(color)
    m = matrix(held)
    teacher = foreign(color)
    records = []
    edits = Counter()
    for i in range(0, len(train), 32):
        obs = counts(train[i : i + 32])
        corrected = revise(obs, teacher)
        policies = dict(
            copy=teacher,
            solo=best(obs),
            revised=corrected,
            shifted=revise(obs, teacher[1:] + teacher[:1]),
        )
        edits.update(changes(m, teacher, corrected))
        records.append(
            dict(
                policies=policies, scores={k: score(m, p) for k, p in policies.items()}
            )
        )
    ranges = {}
    for arm in ("copy", "solo", "shifted"):
        d = [r["scores"]["revised"] - r["scores"][arm] for r in records]
        ranges[arm] = [min(d), max(d)]
    return summarize(records) | dict(
        changes=edits,
        paired_ranges=ranges,
        foreign=teacher,
        local=best(matrix(source)),
        held=m,
        local_accuracy=score(m, best(matrix(source))),
        opportunity=score(m, best(m)) - score(m, teacher),
        best_constant=max(score(m, (j,) * 4) for j in INDEX),
    )


def run():
    results = {c: study(c) for c in COLORS}
    gain = gains(results, "revised")
    net = sum(
        x["changes"]["repaired"] - x["changes"]["damaged"] for x in results.values()
    )
    ok = (
        min(gain["solo"], gain["copy"]) >= 0.005
        and gain["shifted"] > 0
        and net > 0
        and all(
            x["accuracy"]["revised"] >= x["accuracy"]["copy"] - 0.01
            for x in results.values()
        )
    )
    return dict(
        outcome="positive" if ok else "negative",
        gains=gain,
        net=net,
        missing_by_reason=dict(invalid_measurement=0, missing_decision=0),
        types=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
