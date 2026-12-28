"""Evaluate a five-integer recipient after removing its source library."""

from collections import defaultdict
from math import sumprod
import json
from pathlib import Path
from random import Random
from statistics import fmean
import subprocess
import sys
from tempfile import TemporaryDirectory

import sounding_choice as x

SITES = ((72403, 2020, 2021), (72528, 2020, 2021))
PATH = x.ROOT / "igra_east.csv"
SHA = "901b17bea8731b33e3cbd4161ac2a87ed00a25f60293ca95c9015056a0a6d80a"
OTHERS = ("lookup", "fixed", "slope", "matched", "broken")


def targets(rows, seed=None):
    g = [y[0] - y[1] for _, _, y in rows]
    if seed is None:
        return g
    rng = Random(seed)
    groups = defaultdict(list)
    for i, (day, _, _) in enumerate(rows):
        groups[day[:6]].append(i)
    out = g.copy()
    for group in groups.values():
        p = group.copy()
        rng.shuffle(p)
        for i, j in zip(group, p, strict=True):
            out[i] = g[j]
    return out


def fit(bank, seed=None):
    rows = bank[0]
    g = targets(rows, seed)
    cols = list(zip(*[(1, *(v / 10 for v in obs)) for _, obs, _ in rows], strict=True))
    # Positive-definite penalized normal equations, intercept not penalized.
    system = [
        [sumprod(v, w) + int(i == j != 0) for j, w in enumerate(cols)] + [sumprod(v, g)]
        for i, v in enumerate(cols)
    ]
    for i, row in enumerate(system):
        system[i] = [v / row[i] for v in row]
        for j, other in enumerate(system):
            if i != j:
                system[j] = [
                    a - other[i] * b for a, b in zip(other, system[i], strict=True)
                ]
    return [round(row[-1] * 10000) for row in system]


READER = """import json, sys
from math import sumprod
coefficients, batch = json.load(sys.stdin)
print(json.dumps([int(sumprod(coefficients, [10, *obs]) > 0) for obs in batch]))
"""


def retained(note, obs):
    if (
        len(note) != 5
        or any(len(o) != 4 for o in obs)
        or any(type(t) is not int for row in (note, *obs) for t in row)
    ):
        raise ValueError("expected five coefficients and four anchor temperatures")
    with TemporaryDirectory() as d:
        out = subprocess.check_output(
            [sys.executable, "-I", "-S", "-c", READER],
            input=json.dumps([note, obs]),
            cwd=d,
            text=True,
        )
    return json.loads(out)


def evaluate(sample, bank, note, broken):
    obs = [x.anchors(h) for _, h in sample]
    ids = retained(note, obs)
    result = []
    groups = defaultdict(list)
    draws = [[] for _ in broken]
    for (day, h), o, a in zip(sample, obs, ids, strict=True):
        b = x.decide(o, bank)
        c = x.slope(o)
        permuted = [int(sumprod(m, [10, *o]) > 0) for m in broken]
        y = [x.loss(h, q) for q in x.Q]
        for col, p in zip(draws, permuted, strict=True):
            col.append(y[p])
        v = dict(
            note=y[a],
            lookup=y[b],
            slope=y[c],
            fixed=y[bank[1]],
            broken=fmean(y[p] for p in permuted),
            oracle=min(y),
        )
        row = dict(day=day, action=a, lookup=b, slope=c, errors=y, loss=v)
        result.append(row)
        groups[day[:6]].append(row)
    mixed = 0
    for g in groups.values():
        choices = [r["action"] for r in g]
        mixed += len(set(choices)) == 2
        u, t = x.assign([r["errors"] for r in g], choices)
        for r, e, z in zip(g, u, t, strict=True):
            r["loss"].update(matched=e, optimal=z)
    loss = x.mean_maps([r["loss"] for r in result])
    gain = {k: loss[k] - loss["note"] for k in OTHERS}
    bad = list(map(fmean, draws))
    return dict(
        n=len(ids),
        n200=sum(ids),
        mixed=mixed,
        disagree={
            k: sum(r[k] != r["action"] for r in result) for k in ("lookup", "slope")
        },
        loss=loss,
        gain=gain,
        ceiling=loss["matched"] - loss["optimal"],
        broken_range=[min(bad), max(bad)],
        broken_losses=bad,
        records=result,
    )


def gate(site_gain, proportions):
    gain = x.mean_maps(site_gain)
    useful = all(
        gain[k] >= (0.05 if k == "slope" else 0.10) and min(s[k] for s in site_gain) > 0
        for k in ("slope", "fixed", "matched", "broken")
    )
    close = min(s["lookup"] for s in site_gain) >= -0.05 and gain["lookup"] >= -0.05
    retrieval = gain["fixed"] - gain["lookup"] >= 0.10 and all(
        s["fixed"] > s["lookup"] for s in site_gain
    )
    varied = x.varied(proportions)
    return dict(
        passed=useful and close and retrieval and varied,
        utility=useful,
        close=close,
        retrieval=retrieval,
        varied=varied,
        gain=gain,
    )


def run():
    bank = x.library(x.load()[0])
    note = fit(bank)
    broken = [fit(bank, 38117 + i) for i in range(64)]
    sites = [
        evaluate(sample, bank, note, broken) for sample in x.read(PATH, SHA, SITES)
    ]
    choices = [z.pop("records") for z in sites]
    shuffled = [
        fmean(v) for v in zip(*(z.pop("broken_losses") for z in sites), strict=True)
    ]
    blocks = [x.blocks(z, "note", OTHERS) for z in choices]
    decision = gate([z["gain"] for z in sites], [z["n200"] / z["n"] for z in sites])
    return x.package(
        dict(
            summary=dict(
                **decision,
                note=note,
                site=sites,
                ci=x.intervals(blocks, 38117, OTHERS),
                broken_range=[min(shuffled), max(shuffled)],
            ),
            records=choices,
            broken=shuffled,
        )
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        for args in SITES:
            for r in x.profiles(Path(sys.argv[2]), *args):
                print(r)
    else:
        print(json.dumps(run(), separators=(",", ":")))
