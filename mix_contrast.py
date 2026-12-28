"""Select between archived regressions by paired contrasts on new publications."""

from collections import defaultdict, Counter
from hashlib import sha256
from itertools import combinations
import json
from math import sqrt
from pathlib import Path
from random import Random
import re
from statistics import mean, fmean
import sys
from external_formulas import external, predict
from shake_holdout import choices
from shake_lab import data, mix, split

ROOT = Path(__file__).parent / "evidence"
FILE = ROOT / "scm_panels.json"
BOOK = "905abfc3c02e036b21fec9ac161e3519b940220b14780036b567b8f1da3a8f28"
SHA = "35dce11a6b7c45d0700c2f86a63f75efa281bca3443312dd66000b7cd33d78df"
S = 10**6
IDS = (1, 2, 5)
ARMS = ("continue", "personal", "ratio")


def reference(u):
    u = u.strip().lower().rstrip("/")
    doi = re.search(r"10[.][0-9]{4,9}/.+", u)
    return doi[0] if doi else u


def extract(path):
    """Only the optional workbook conversion needs openpyxl."""
    from openpyxl import load_workbook

    if sha256(path.read_bytes()).hexdigest() != BOOK:
        raise ValueError("source hash")
    w = load_workbook(path, data_only=True).active
    merged = {}
    for z in w.merged_cells.ranges:
        if z.min_col == 25:
            for i in range(z.min_row, z.max_row + 1):
                merged[i] = w.cell(z.min_row, 25).value
    old = {mix(r) for r in [*data(), *external(0)]}
    groups = defaultdict(list)
    refs = defaultdict(set)
    for i, r in enumerate(list(w.values)[1:], 2):
        if not r[0] or r[6] != 0 or min(r[1:10]) < 0 or min(r[1], r[2], r[9]) <= 0:
            continue
        key = mix(tuple(r[j] for j in (1, 7, 5, 2, 8, 3, 4)))
        if min(max(abs(a - b) for a, b in zip(key, v)) for v in old) <= 10:
            continue
        ref = reference(merged.get(i) or r[-1])
        groups[ref].append((i, key, r[9]))
        refs[key].add(ref)
    out = {}
    for name, values in groups.items():
        unique = defaultdict(list)
        for i, key, y in values:
            if len(refs[key]) == 1:
                unique[key].append((i, y))
        if len(unique) >= 6:
            out[name] = [
                dict(key=k, measurements=labels) for k, labels in unique.items()
            ]
    return out


def panels():
    if sha256(FILE.read_bytes()).hexdigest() != SHA:
        raise ValueError("SCM input")
    dev, held = {}, {}
    for name, rows in json.loads(FILE.read_text()).items():
        first = min(i for r in rows for i, y in r["measurements"])
        records = [(*v["key"], 28, mean(y for i, y in v["measurements"])) for v in rows]
        dest = dev if first <= 458 else held
        dest[name] = sorted(
            records,
            key=lambda r: sha256(("scm-contrast/" + str(r[:7])).encode()).digest(),
        )
    if (len(dev), len(held)) != (8, 26):
        raise ValueError("publication count")
    return dev, held


def query(delta):
    pairs = list(combinations(range(len(delta)), 2))
    return (
        max(pairs, key=lambda t: abs(delta[t[0]] - delta[t[1]])),
        max(pairs, key=lambda t: sum(abs(delta[j]) for j in t)),
    )


def select(pair, models, y, raw=False):
    i, j = pair

    def error(z):
        x, w = z[i] - y[i], z[j] - y[j]
        return x * x + w * w if raw else abs(x - w)

    return int(error(models[1]) < error(models[0]))


def rmse(z, y):
    e = [a - b for a, b in zip(z, y, strict=True)]
    return sqrt(mean((x - y) ** 2 for x, y in combinations(e, 2))) / S


def forecasts(inputs):
    paths = choices()
    if (
        tuple(
            i
            for i, (a, b) in enumerate(zip(paths["continue"], paths["personal"]))
            if a != b
        )
        != IDS
    ):
        raise ValueError("archive drift")
    paths["ratio"] = ["(c+s+f)/w"] * 8
    return [
        [
            round(mean(v) * S)
            for v in zip(
                *(predict(split(i)[0], inputs, paths[arm][i]) for i in IDS), strict=True
            )
        ]
        for arm in ARMS
    ]


def sequence(panels, training):
    # Batch only the input columns. Each regression was fitted on its UCI training data.
    groups = {
        k: (v[: len(v) // 2] if training else v[len(v) // 2 :])
        for k, v in panels.items()
    }
    estimates = forecasts([r[:8] for rows in groups.values() for r in rows])
    start = 0
    for name, rows in groups.items():
        end = start + len(rows)
        yield name, [v[start:end] for v in estimates], [round(S * r[-1]) for r in rows]
        start = end


def proposed(models, lookup):
    a, b, _ = models
    chosen, absolute = query([x - y for x, y in zip(a, b)])
    return chosen, absolute, select(chosen, models, {i: lookup(i) for i in chosen})


def summarize(panels):
    decisions = {}
    for name, v, y in sequence(panels, True):
        q, g, arm = proposed(v, y.__getitem__)
        pairs = list(combinations(range(len(y)), 2))
        counts = Counter(select(t, v, y) for t in pairs)
        decisions[name] = dict(
            pool=len(y),
            q=q,
            g=g,
            chosen=arm,
            absolute=select(g, v, y),
            raw=select(q, v, y, True),
            pair_counts=[counts[0], counts[1]],
        )
    for name, v, y in sequence(panels, False):
        item = decisions[name]
        losses = [rmse(z, y) for z in v]
        a, b = item["pair_counts"]
        scores = dict(zip(ARMS, losses))
        scores.update(
            chosen=losses[item["chosen"]],
            absolute=losses[item["absolute"]],
            raw=losses[item["raw"]],
            uniform=(a * losses[0] + b * losses[1]) / (a + b)
            if a * b
            else losses[int(b > 0)],
            oracle=min(losses[:2]),
        )
        item.update(test=len(y), scores=scores, separation=rmse(v[0], v[1]))
    rows = list(decisions.values())
    scores = {k: fmean(r["scores"][k] for r in rows) for k in rows[0]["scores"]}
    delta = {
        k: [r["scores"][k] - r["scores"]["chosen"] for r in rows]
        for k in scores
        if k != "chosen"
    }
    gain = {k: fmean(z) for k, z in delta.items()}
    passed = gain["absolute"] >= 0.05 and gain["uniform"] >= 0.02
    adoption = passed and all(gain[arm] >= 0.02 for arm in ARMS)
    wins = {
        k: [sum(d > 0 for d in z), sum(d < 0 for d in z), sum(d == 0 for d in z)]
        for k, z in delta.items()
    }
    return dict(
        scores=scores,
        gain=gain,
        wlt=wins,
        passed=passed,
        adoption=adoption,
        different=sum(r["q"] != r["g"] for r in rows),
        changes=sum(r["chosen"] != r["absolute"] for r in rows),
        regret={k: v - scores["oracle"] for k, v in scores.items() if k != "ratio"},
        decision_counts=Counter(x["chosen"] for x in rows),
        details=decisions,
        delta=delta,
    )


def run():
    dev, held = panels()
    result = summarize(held)
    diff = result.pop("delta")
    items = result.pop("details")
    rng = Random(414)
    draws = [rng.choices(range(len(held)), k=len(held)) for _ in range(2000)]
    intervals = {}
    for k, v in diff.items():
        values = sorted(fmean(v[i] for i in ids) for ids in draws)
        intervals[k] = [values[49], values[1949]]
    return dict(
        summary=result,
        intervals=intervals,
        omit={
            k: [fmean(v[:i] + v[i + 1 :]) for i in range(len(v))]
            for k, v in diff.items()
        },
        publications=items,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    if sys.argv[1:]:
        print(json.dumps(extract(Path(sys.argv[1])), separators=(",", ":")))
    else:
        print(render())
