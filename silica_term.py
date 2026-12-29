"""Test one shared correction on disjoint silica-fume publications."""

from collections import defaultdict
from hashlib import sha256
import json
from statistics import fmean, mean
from mix_contrast import BOOK, S, ROOT, panels, forecasts, reference, rmse
from external_formulas import external
from shake_lab import data, mix

FILE = ROOT / "silica_refs.json"
DIGEST = "720b980cdfbf540aced2a39bfb254a596d7c8bd574e525b6d4118f4006622212"
FLOORS = dict(raw=0.25, cement=0.1, scale=0.1)


def extract(path, limit=36):
    """Rebuild the ordered Liu et al. v2 extract. Remaining labels are not exported."""
    from openpyxl import load_workbook

    if sha256(path.read_bytes()).hexdigest() != BOOK:
        raise ValueError("workbook mismatch")
    w = load_workbook(path, data_only=True).active
    refs = {}
    for z in w.merged_cells.ranges:
        if z.min_col == 25:
            for i in range(z.min_row, z.max_row + 1):
                refs[i] = w.cell(z.min_row, 25).value
    old = {mix(r) for r in [*data(), *external(0)]}
    groups = defaultdict(lambda: defaultdict(list))
    owners = defaultdict(set)
    for i, r in enumerate(list(w.values)[1:], 2):
        if not r[0] or min(r[1:10]) < 0 or min(r[1], r[2], r[9]) <= 0:
            continue
        base = mix(tuple(r[j] for j in (1, 7, 5, 2, 8, 3, 4)))
        sf = round(r[6], 1)
        if sf <= 10 and any(
            max(abs(a - b) for a, b in zip(base, v, strict=True)) <= 10 for v in old
        ):
            continue
        name = reference(refs.get(i) or r[-1])
        key = (*base, sf)
        owners[key].add(name)
        groups[name][key].append([i, r[9]])
    omitted = set().union(*panels())
    selected = {}
    for name, g in groups.items():
        if name in omitted:
            continue
        uniq = sorted(t for t in g if len(owners[t]) == 1)
        if len(uniq) >= 3 and len({t[7] for t in uniq}) >= 2:
            selected[name] = [[t, g[t]] for t in uniq]
    order = sorted(
        selected, key=lambda name: sha256(("sf-only/" + name).encode()).digest()
    )
    if len(order) != 61:
        raise ValueError("reference count")
    return {n: selected[n] for n in order[:limit]}


def decode(payload):
    return {
        name: [(*x, round(mean(y for _, y in obs) * S)) for x, obs in rows]
        for name, rows in payload.items()
    }


def slices():
    if sha256(FILE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("extract mismatch")
    rows = list(decode(json.loads(FILE.read_text())).items())
    parts = dict(rows[:16]), dict(rows[16:])
    if [(len(p), sum(map(len, p.values()))) for p in parts] != [(16, 117), (20, 154)]:
        raise ValueError("partition")
    return parts


def design(keys):
    if any(len(x) != 8 for x in keys):
        raise ValueError("predictors only")
    z = forecasts([(*x[:7], 28) for x in keys])[:2]
    c = forecasts([(x[0] + x[7], *x[1:7], 28) for x in keys])[:2]
    return z, c, [x[7] / x[3] for x in keys]


def prepare(groups):
    xs = [r[:8] for rows in groups.values() for r in rows]
    z, c, t = design(xs)
    pos = 0
    for rows in groups.values():
        ix = slice(pos, pos + len(rows))
        yield [r[8] for r in rows], [v[ix] for v in z], [v[ix] for v in c], t[ix]
        pos += len(rows)


def center(x):
    mu = fmean(x)
    return [v - mu for v in x]


def learn(rows, scale):
    xy, xx = [], []
    for y, arms, _, sf in rows:
        for z in arms:
            x = center([v / S for v in z] if scale else sf)
            e = center([(a - b) / S for a, b in zip(y, z, strict=True)])
            xy.append(fmean(u * v for u, v in zip(x, e, strict=True)))
            xx.append(fmean(u * u for u in x))
    return fmean(xy) / fmean(xx)


def correct(z, x, b):
    return [v + round(b * u * S) for v, u in zip(z, x, strict=True)]


def stats(rows):
    out = {}
    for k, floor in FLOORS.items():
        ds = [r[k] for r in rows]
        out[k] = dict(
            gain=fmean(ds),
            floor=floor,
            wlt=[
                sum(d > 0 for d in ds),
                sum(d < 0 for d in ds),
                sum(d == 0 for d in ds),
            ],
            min_delete=(sum(ds) - max(ds)) / (len(ds) - 1),
        )
    return out


def pass_all(arms):
    return all(
        v["gain"] >= v["floor"] and v["min_delete"] > 0
        for arm in arms
        for v in stats(arm).values()
    )


def evaluate(row, b, a):
    y, zs, cs, sf = row
    return [
        dict(
            raw=rmse(z, y),
            cement=rmse(c, y),
            scale=rmse(correct(z, [v / S for v in z], a), y),
            term=rmse(correct(z, sf, b), y),
        )
        for z, c in zip(zs, cs, strict=True)
    ]


def run():
    dev, test = slices()
    rows = list(prepare(dev))
    b, a = learn(rows, False), learn(rows, True)
    details = {
        n: evaluate(row, b, a) for n, row in zip(test, prepare(test), strict=True)
    }
    arms = [[u[j] for u in details.values()] for j in range(2)]
    deltas = [[{k: r[k] - r["term"] for k in FLOORS} for r in arm] for arm in arms]
    # Influence of development publications on the learned coefficient only.
    loo = [learn(rows[:i] + rows[i + 1 :], False) for i in range(len(rows))]
    return dict(
        summary=dict(
            b=b,
            scale=a,
            dev_range=[min(loo), max(loo)],
            means=[{k: fmean(r[k] for r in arm) for k in arm[0]} for arm in arms],
            comparisons=list(map(stats, deltas)),
            passed=pass_all(deltas),
        ),
        order=["continue", "personal"],
        scores=details,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
