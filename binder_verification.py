"""Two-label rule verification under binder shifts on recorded 28-day strengths."""

import json
import math
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
from statistics import mean

from shake_lab import data, mix, residual

FAMILIES = ("plain", "fly_ash", "slag", "both")
RULES = ("linear", "cement/water", "binder/water", "water/binder")
SCALE = 10**6


def family(x):
    return FAMILIES[2 * (x[1] > 0) + (x[2] > 0)]


def samples(rows):
    groups = defaultdict(list)
    for row in rows:
        if len(row) != 9 or not all(map(math.isfinite, row)):
            raise ValueError("missing or nonfinite measurement")
        if row[7] == 28:
            groups[mix(row)].append(Fraction(str(row[-1])))
    return {x: mean(values) for x, values in groups.items()}


def partition(points, target):
    train = {x: y for x, y in points.items() if family(x) != target}
    held = sorted(
        (x for x in points if family(x) == target),
        key=lambda x: sha256(("binder-v1/" + str(x)).encode()).digest(),
    )
    cut = len(held) // 2
    if cut < 2 or not train:
        raise ValueError("insufficient mixes")
    return train, held[:cut], held[cut:]


def predict(train, queries):
    """Extend the source least-squares projection to unlabeled query mixes."""
    inputs = [*train, *queries]
    columns = [[1.0] * len(inputs), *zip(*inputs)]
    cement, slag, ash, water = columns[1:5]
    binder = list(map(sum, zip(cement, slag, ash)))
    extra = [
        None,
        [c / w for c, w in zip(cement, water)],
        [b / w for b, w in zip(binder, water)],
        [w / b for b, w in zip(binder, water)],
    ]
    # Query targets are zero, so their residuals are negative predictions.
    y = list(map(float, train.values())) + [0.0] * len(queries)
    output = []
    for feature in extra:
        errors = residual(
            y, columns if feature is None else columns + [feature], len(train)
        )
        output.append([round(-v * SCALE) for v in errors[len(train) :]])
    return dict(zip(queries, zip(*output, strict=True), strict=True))


def errors(predictions, points):
    return {
        name: math.sqrt(
            mean(
                (values[i] / SCALE - float(points[x])) ** 2
                for x, values in predictions.items()
            )
        )
        for i, name in enumerate(RULES)
    }


def source_validation(train):
    """Each source family serves once as validation. No target data enter."""
    scores = []
    for group in sorted(set(map(family, train))):
        fit = {x: y for x, y in train.items() if family(x) != group}
        held = [x for x in train if family(x) == group]
        scores.append(errors(predict(fit, held), train))
    return {name: mean(row[name] for row in scores) for name in RULES}


def fixed_pair(p):
    def spread(x):
        return max(p[x]) - min(p[x])

    return tuple(sorted(p, key=spread, reverse=True)[:2])


def second(p, first, feedback):
    left, right = sorted(range(len(RULES)), key=lambda i: abs(p[first][i] - feedback))[
        :2
    ]
    return max(
        (x for x in p if x != first), key=lambda x: abs(p[x][left] - p[x][right])
    )


def select(p, truth, pair):
    return min(
        range(len(RULES)), key=lambda i: sum((p[x][i] - truth[x]) ** 2 for x in pair)
    )


def routes(p, truth):
    """Exact choice counts. Predictions and assay means share micro-MPa units."""
    first, fixed = fixed_pair(p)
    adaptive = second(p, first, truth[first])
    pairs = {
        "adaptive": [(first, adaptive)],
        "fixed": [(first, fixed)],
        "uniform": combinations(p, 2),
        "random_second": ((first, x) for x in p if x != first),
        # Marginal over all permutations of the feedback, including identity.
        "permuted": ((first, second(p, first, truth[x])) for x in p),
    }
    return {
        name: Counter(select(p, truth, pair) for pair in choices)
        for name, choices in pairs.items()
    }


def fold(points, target):
    train, pool, test = partition(points, target)
    validation = source_validation(train)
    source = min(validation, key=validation.get)
    p = predict(train, pool)
    truth = {x: points[x] * SCALE for x in pool}
    first, fixed = fixed_pair(p)
    adaptive = second(p, first, truth[first])
    counts = {
        policy: {RULES[i]: n for i, n in tally.items()}
        for policy, tally in routes(p, truth).items()
    }
    selection = dict(
        source=source,
        source_validation=validation,
        first=first,
        adaptive_second=adaptive,
        fixed_second=fixed,
        assays=[
            dict(mix=x, mpa=float(points[x]), predictions=[v / SCALE for v in p[x]])
            for x in dict.fromkeys([first, adaptive, fixed])
        ],
        counts=counts,
    )
    held = predict(train, test)
    rules = errors(held, points)
    scores = {
        policy: mean(rules[k] for k, n in tally.items() for _ in range(n))
        for policy, tally in counts.items()
    }
    scores.update(
        source=rules[source],
        oracle=min(rules.values()),
        ensemble=math.sqrt(
            mean((mean(v) / SCALE - float(points[x])) ** 2 for x, v in held.items())
        ),
    )
    return dict(
        sizes=dict(source=len(train), pool=len(pool), test=len(test)),
        selection=selection,
        rules=rules,
        rmse=scores,
        regret={k: v - scores["oracle"] for k, v in scores.items() if k != "ensemble"},
    )


def summarize(rows):
    macro = {k: mean(r[k] for r in rows) for k in rows[0]}
    gains = {k: [r[k] - r["adaptive"] for r in rows] for k in macro if k != "adaptive"}
    wins = {k: sum(g > 0 for g in series) for k, series in gains.items()}
    delta = {k: mean(series) for k, series in gains.items()}
    passed = all(
        delta[k] >= 0.20 and wins[k] >= 3 for k in ("fixed", "uniform")
    ) and all(delta[k] > 0 for k in ("ensemble", "source", "random_second", "permuted"))
    return dict(
        macro_rmse=macro,
        paired_gains=gains,
        mean_gain=delta,
        strict_wins=wins,
        passed=passed,
    )


def run():
    try:
        rows = data()
        points = samples(rows)
        results = {name: fold(points, name) for name in FAMILIES}
    except (ValueError, ArithmeticError, FileNotFoundError) as error:
        return dict(outcome="inconclusive", reason=str(error))
    summary = summarize([f["rmse"] for f in results.values()])
    return dict(
        outcome="positive" if summary["passed"] else "negative",
        day28_rows=sum(r[7] == 28 for r in rows),
        mixes=len(points),
        missing_by_reason={"missing_or_nonfinite": 0},
        family_order=FAMILIES,
        rule_order=RULES,
        summary=summary,
        folds=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
