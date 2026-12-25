"""Nested local choice between archived features or simple ingredient ratios."""

import json
from hashlib import sha256
from math import fsum, sqrt
from statistics import mean

from external_formulas import external, predict
from recipient_fit import folds
from shake_holdout import choices
from shake_lab import mix
from shake_withdraw import ARMS

BINDER = "(c+s+f)/w"


def originals():
    paths = choices()
    return list(dict.fromkeys(e.replace(" ", "") for arm in ARMS for e in paths[arm]))


def libraries():
    # Keep the frozen subset. For the non-equivalent omission see correction.md.
    archive = [e for i, e in enumerate(originals(), 1) if i not in (7, 9, 12)]
    ratios = []
    for x in ("c", "(c+s)", "(c+f)", "(c+s+f)"):
        ratios.extend([f"{x}/w", f"{x}/(w+p)", f"w/{x}"])
    return ["0", *archive], ["0", *ratios]


def sensitivity_libraries():
    items = originals()
    full = ["0", *[e for i, e in enumerate(items, 1) if i not in (9, 12)]]
    return [e for e in full if e != items[2]], full


def inner(train):
    ordered = sorted(
        train, key=lambda r: sha256(("retrieve-v1/" + str(mix(r))).encode()).digest()
    )
    for i in range(5):
        fit = [row for j, row in enumerate(ordered) if j % 5 != i]
        if len(fit) < 12:
            raise ValueError("insufficient data for selection")
        yield fit, ordered[i::5]


def sse(values, rows):
    return fsum((p - r[-1]) ** 2 for p, r in zip(values, rows, strict=True))


def select(train, candidates):
    parts = list(inner(train))
    losses = {
        e: fsum(sse(predict(fit, valid, e), valid) for fit, valid in parts)
        for e in candidates
    }
    return min(losses, key=losses.get), losses


def block(train, held, candidates):
    chosen, losses = select(train, candidates)
    predictions = {e: predict(train, held, e) for e in candidates}
    held_errors = {e: sse(p, held) for e, p in predictions.items()}
    average = [
        mean(row) for row in zip(*(predictions[e] for e in candidates[1:]), strict=True)
    ]
    best = min(held_errors, key=held_errors.get)
    return dict(
        train=len(train),
        test=len(held),
        chosen=chosen,
        inner_sse=losses,
        sse=held_errors[chosen],
        oracle=best,
        oracle_sse=held_errors[best],
        ensemble_sse=sse(average, held),
        held_sse=held_errors,
    )


def pooled(losses, n):
    return sqrt(fsum(losses) / n)


def summarize(blocks, n):
    scores = {
        key: pooled((b[key] for b in blocks), n)
        for key in ("sse", "oracle_sse", "ensemble_sse")
    }
    return dict(
        rmse=scores["sse"],
        oracle=scores["oracle_sse"],
        ensemble=scores["ensemble_sse"],
        regret=scores["sse"] - scores["oracle_sse"],
        blocks=blocks,
    )


def evaluate(rows, exclusion=None):
    parts = list(folds(rows, exclusion))
    archive, ratios = [
        summarize([block(train, held, candidates) for train, held in parts], len(rows))
        for candidates in libraries()
    ]
    fixed = {
        e: pooled((b["held_sse"][e] for b in ratios["blocks"]), len(rows))
        for e in ("0", BINDER)
    }
    differences = [
        sqrt(y["sse"] / y["test"]) - sqrt(x["sse"] / x["test"])
        for x, y in zip(archive["blocks"], ratios["blocks"], strict=True)
    ]
    return dict(
        archive=archive,
        ratios=ratios,
        fixed=fixed,
        block_gains=differences,
        gain=ratios["rmse"] - archive["rmse"],
        wins=sum(v > 0 for v in differences),
    )


def passed(gain, wins, linear, binder, neighbor):
    return gain >= 0.05 and wins >= 4 and min(linear, binder, neighbor) > 0


def run():
    rows = external()
    main = evaluate(rows)
    sensitivity = evaluate(rows, 20)
    selected = main["archive"]["rmse"]
    adopt = passed(
        main["gain"],
        main["wins"],
        main["fixed"]["0"] - selected,
        main["fixed"][BINDER] - selected,
        sensitivity["gain"],
    )
    return dict(
        outcome="positive" if adopt else "negative",
        missing_by_reason=dict(missing_mix=0, invalid_fit=0),
        primary=main,
        candidate_sensitivity={
            k: summarize(
                [block(train, test, candidates) for train, test in folds(rows)],
                len(rows),
            )
            for k, candidates in zip(
                ("swap", "full"), sensitivity_libraries(), strict=True
            )
        },
        excluded_neighbors=sensitivity,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
