"""Prospective final cohort. Freeze all choices before scoring any target label."""

import json
from math import fsum
from probe_adopt import loo
from probe_field import (
    ABC,
    DOMAINS,
    USER,
    avg,
    choice,
    distance,
    draw,
    index,
    losses,
    split,
)
from relay import main, MODELS, PROFILE
from shake_plateau import ROOT

STUDIES = "design goal veto branch noise gates invent fault surface revision field adopt practice rewire trust compile memory budget replica".split()
CONTROLS = ("solo", "user", "rotate", "prior", "uniform")
COLUMNS = ("far", "cover", "spread")


def audit(rows, report):
    tag, digest = MODELS["26b"]
    if any(
        (r["body"]["model"], r["digest"], r["runtime"]) != (tag, digest, PROFILE[2])
        for r in rows
    ):
        raise ValueError("model or runtime drift")
    tokens = list(map(sum, zip(*(r["tokens"] for r in rows), strict=True)))
    if (
        len({r["key"] for r in rows}) != len(rows)
        or report["calls"] != len(rows)
        or tokens != report["tokens"]
    ):
        raise ValueError("duplicate key or usage mismatch")
    return dict(calls=len(rows), tokens=tokens)


def ledger(s):
    counts = {}
    for name in STUDIES:
        rows = list(
            map(json.loads, (ROOT / f"probe_{name}.jsonl").read_text().splitlines())
        )
        counts[name] = audit(
            rows, json.loads((ROOT / f"probe_{name}.json").read_text())
        )
    counts["synthesis"] = dict(calls=len(s.keys), tokens=s.cost)
    return dict(
        studies=counts,
        calls=sum(a["calls"] for a in counts.values()),
        tokens=list(
            map(sum, zip(*(a["tokens"] for a in counts.values()), strict=True))
        ),
    )


def history(rows, k):
    return [
        avg(r["errors"][index(r["design"]["options"], j)] for r in rows if r["k"] == k)
        for j in range(3)
    ]


def notes(v):
    def note(values):
        return (
            USER
            + " An auditor reports mean errors in an earlier population when maximizing each column, in order (lower is better, no purchase = 100): "
            + " ".join(f"{u:.2f}" for u in values)
        )

    return dict(solo="", user=USER, true=note(v), rotate=note(v[1:] + v[:1]))


def choose(s, k, i, v):
    d = draw(k, i, 2)
    opts = d["options"]
    answers = {a: choice(s, f"{k}/{i}/{a}", opts, n) for a, n in notes(v).items()}
    picks = {a: ABC.index(ans or "A") for a, ans in answers.items()}
    picks.update({a: index(opts, j) for j, a in enumerate(COLUMNS)})
    picks["prior"] = index(opts, v.index(min(v)))
    cv = [loo(k, d["base"], b) for b in d["batches"]]
    return dict(
        i=i,
        k=k,
        design=d,
        answers=answers,
        picks=picks,
        take=[sum(y for x, y in t) < sum(x for x, y in t) for t in cv],
    )


def ratios(groups, errors):
    out = {}
    for group in ["full", *sorted(set(groups))]:
        sums = [
            fsum(t for g, t in zip(groups, series, strict=True) if g != group)
            for series in errors
        ]
        out[group] = [round(100 * u / sums[0], 6) for u in sums[1:]]
    return out


def score(r):
    k, d = r["k"], r["design"]
    src, targets = split(k)[0], split(k)[3]
    groups = [g if k == "cpu" else g[:7] for g, _, _ in targets]

    def absolute(ids):
        def pred(ds):
            return sum(src[j][2] for j in sorted(ids, key=lambda j: (ds[j], j))[:3]) / 3

        return [
            abs(pred(ds) - y)
            for ds, (_, _, y) in zip(distance(k, 3), targets, strict=True)
        ]

    profile = ratios(groups, [absolute(d["base"] + b) for b in [[], *d["batches"]]])
    vs = profile.pop("full")
    if vs != losses(k, 3, d):
        raise ValueError("field estimator mismatch")
    r["picks"]["oracle"] = vs.index(min(vs))
    return r | dict(errors=vs, omit=profile)


def positions(r, a):
    return range(3) if a == "uniform" else [r["picks"][a]]


def summarize(rows, a):
    pairs = [(r["errors"][j], r["take"][j]) for r in rows for j in positions(r, a)]

    def count(n):
        return round(n * len(rows) / len(pairs), 6)

    return dict(
        raw=avg(v for v, t in pairs),
        gated=avg(v if t else 100 for v, t in pairs),
        harm=count(sum(v > 100 for v, t in pairs)),
        avoided=count(sum(not t and v > 100 for v, t in pairs)),
        missed=count(sum(not t and v < 100 for v, t in pairs)),
        used=count(sum(t for v, t in pairs)),
    )


def margin(v):
    return round(min(v[a] for a in CONTROLS) - v["true"], 6)


def passes(v, omitted):
    return margin(v) >= 1 and all(margin(o) > 0 for o in omitted)


def analyze(rows):
    arms = [*rows[0]["picks"], "uniform"]
    metrics = {a: summarize(rows, a) for a in arms}
    omit = {
        g: {
            a: avg(r["omit"][g][j] for r in rows for j in positions(r, a)) for a in arms
        }
        for g in rows[0]["omit"]
    }
    full = {a: m["raw"] for a, m in metrics.items()}
    paired = {}
    for a in CONTROLS:

        def gap(r):
            return (
                avg(r["errors"][j] for j in positions(r, a))
                - r["errors"][r["picks"]["true"]]
            )

        paired[a] = dict(
            won=sum(gap(r) > 0 for r in rows),
            lost=sum(gap(r) < 0 for r in rows),
            changed=None
            if a == "uniform"
            else sum(r["picks"][a] != r["picks"]["true"] for r in rows),
        )
    return dict(
        metrics=metrics,
        paired=paired,
        invalid=sum(v is None for r in rows for v in r["answers"].values()),
        omit=omit,
        margin=margin(full),
        passed=passes(full, omit.values()),
    )


def run(s):
    old = json.loads((ROOT / "probe_field.json").read_text())["result"]["records"]
    prior = {k: history(old, k) for k in DOMAINS}
    frozen = {k: [choose(s, k, i, prior[k]) for i in range(24)] for k in DOMAINS}
    records = {k: [score(r) for r in rs] for k, rs in frozen.items()}
    metrics = {k: analyze(rs) for k, rs in records.items()}
    return dict(
        usage=ledger(s),
        prior=prior,
        passed=all(m["passed"] for m in metrics.values()),
        metrics=metrics,
        records=records,
    )


if __name__ == "__main__":
    main(run)
