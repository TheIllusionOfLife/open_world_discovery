"""Compare transporting fitted predictions with relearning local coefficients."""

import json
from hashlib import sha256
from math import sqrt
from statistics import mean

from external_formulas import external, predict
from shake_holdout import choices
from shake_lab import BLOCKS, mix, residual, split


def folds(rows, exclusion=None):
    ordered = sorted(
        rows, key=lambda r: sha256(("recipient-v1/" + str(mix(r))).encode()).digest()
    )
    for i in range(6):
        held = ordered[i::6]
        train = [r for j, r in enumerate(ordered) if j % 6 != i]
        if exclusion is not None:
            train = [
                r
                for r in train
                if all(
                    max(abs(x - y) for x, y in zip(r[:7], t[:7])) > exclusion
                    for t in held
                )
            ]
        if len(train) < 12 or not held:
            raise ValueError("insufficient local measurements")
        yield train, held


def affine(source, labels, queries):
    n = len(source)
    x = source + queries
    err = residual(labels + [0.0] * len(queries), [[1.0] * len(x), x], n)
    return [round(-v, 8) for v in err[n:]]


def transfer(train, held, expr, i):
    source = predict(split(i)[0], train + held, expr)
    n = len(train)
    return dict(
        frozen=source[n:],
        affine=affine(source[:n], [r[-1] for r in train], source[n:]),
        local=predict(train, held, expr),
    )


def score(predictions, targets):
    return sqrt(mean((p - y) ** 2 for p, y in zip(predictions, targets, strict=True)))


def passed(gains, drop):
    return (
        min(gains[k] for k in ("continue", "other", "affine_personal")) >= 0.05
        and min(gains[k] for k in ("linear", "reference")) > 0
        and min(drop[k] for k in ("continue", "other")) > 0
    )


def evaluate(rows, paths, exclusion=None):
    parts = list(folds(rows, exclusion))
    truth = [r[-1] for _, test in parts for r in test]
    results = {
        mode: {arm: [] for arm in paths} for mode in ("frozen", "affine", "local")
    }
    for arm, expressions in paths.items():
        for i in BLOCKS:
            outputs = [
                transfer(train, test, expressions[i], i) for train, test in parts
            ]
            for mode, arms in results.items():
                pooled = [p for out in outputs for p in out[mode]]
                arms[arm].append(score(pooled, truth))
    local = results["local"]
    controls = local | {
        "affine_personal": results["affine"]["personal"],
        "frozen_personal": results["frozen"]["personal"],
    }
    paired = {
        name: [v - u for v, u in zip(values, local["personal"], strict=True)]
        for name, values in controls.items()
        if name != "personal"
    }
    gains = {name: mean(d) for name, d in paired.items()}
    drop = {name: mean(d[:5] + d[6:]) for name, d in paired.items()}
    return dict(
        passed=passed(gains, drop),
        gains=gains,
        without_history_5=drop,
        paired=paired,
        train_sizes=[len(train) for train, _ in parts],
        test_sizes=[len(test) for _, test in parts],
        rmse={
            mode: {name: mean(v) for name, v in arms.items()}
            for mode, arms in results.items()
        },
        by_history=results,
    )


def run():
    rows = external()
    paths = choices()
    main = evaluate(rows, paths)
    return dict(
        outcome="positive" if main["passed"] else "negative",
        missing_by_reason=dict(missing_mix=0, invalid_fit=0),
        primary=main,
        excluded_neighbors=evaluate(rows, paths, 20),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
