"""Choose a procedure by testing real cases where predictions diverge."""

import csv
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
import json
from random import Random
import sys
from zipfile import ZipFile
from itertools import combinations
from statistics import fmean
from math import sqrt
import site_weights as sw
from plant_cases import ROOT, TEST


def fit(rows, t):
    x = list(zip(*(r[:6] for r in rows), strict=True))
    means = [fmean(c) for c in x]
    scale = [
        sqrt(fmean((v - m) ** 2 for v in c)) or 1 for m, c in zip(means, x, strict=True)
    ]
    z = [[(v - m) / s for v in c] for c, m, s in zip(x, means, scale, strict=True)]
    y = [r[t + 6] for r in rows]
    a = [
        [
            sum(u * v for u, v in zip(c, d, strict=True)) + (i == j)
            for j, d in enumerate(z + [y])
        ]
        for i, c in enumerate(z)
    ]
    for i in range(6):
        a[i] = [v / a[i][i] for v in a[i]]
        for j in range(6):
            if j != i:
                a[j] = [v - a[j][i] * u for u, v in zip(a[i], a[j], strict=True)]
    coef = [r[-1] / s for r, s in zip(a, scale, strict=True)]
    return [fmean(y) - sum(v * m for v, m in zip(coef, means, strict=True)), *coef]


def predict(model, r):
    return round(
        model[0] + sum(v * x for v, x in zip(model[1:], r[:6], strict=True)), 6
    )


def teachers(data):
    sites = sorted({s for s, m in data})
    src = [
        r
        for (s, m), rows in sorted(data.items())
        if s in sites[:4] and m < 12 and len(rows) >= 45
        for r in rows
    ]
    return [fit(src, t) for t in range(2)]


def extract(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != sw.ARCHIVE:
        raise ValueError("archive changed")
    with ZipFile(BytesIO(raw)) as z:
        inner = z.read("PRSA2017_Data_20130301-20170228.zip")
    with ZipFile(BytesIO(inner)) as z:
        for name in sorted(n for n in z.namelist() if n.endswith(".csv"))[6:]:
            with z.open(name) as f:
                for r in csv.DictReader(TextIOWrapper(f)):
                    m = (int(r["year"]) - 2013) * 12 + int(r["month"]) - 3
                    if (
                        36 <= m < 48
                        and int(r["hour"]) in (1, 7, 14, 19)
                        and all(r[k] != "NA" for k in sw.FIELDS)
                    ):
                        yield ",".join(
                            [
                                r["station"],
                                str(m),
                                r["day"],
                                r["hour"],
                                *[r[k] for k in sw.FIELDS],
                            ]
                        )


def probes(local, peer):
    return sorted(range(12, 21), key=lambda j: -abs(peer[j] - local[j]))[:3]


def prefer(local, peer, y, ids):
    return sum(abs(peer[j] - y[j]) - abs(local[j] - y[j]) for j in ids) < 0


def assess(rows, t, model):
    y = [round(r[6 + t] * 1e6) for r in rows]

    def vector(m):
        return [round(predict(m, r) * 1e6) for r in rows]

    peer = vector(model)
    local = vector(fit(rows[:12], t))
    ids = probes(local, peer)
    adopt = prefer(local, peer, y, ids)
    refit = vector(fit(rows[:12] + [rows[j] for j in ids], t))

    def mae(pred):
        return fmean(abs(y[j] - pred[j]) for j in TEST)

    frozen = [mae(p) for p in (local, peer)]
    scale = fmean(frozen) / 100
    a, b = [v / scale for v in frozen]
    rate = fmean(prefer(local, peer, y, c) for c in combinations(range(12, 21), 3))
    blend = mae([(u + v) / 2 for u, v in zip(local, peer, strict=True)]) / scale
    loss = dict(
        local=a,
        peer=b,
        choose=b if adopt else a,
        random=rate * b + (1 - rate) * a,
        blend=blend,
        refit=mae(refit) / scale,
        oracle=min(a, b),
    )
    return dict(ids=ids, adopt=adopt, rate=rate, loss=loss)


def pass_gain(pair):
    return min(pair) > 0 and fmean(pair) >= 0.5


def run():
    path = ROOT / "rival_hours.csv"
    if (
        sha256(path.read_bytes()).hexdigest()
        != "c19890ff857a8dcb51a94ced53791f2aa39c0c46aae82736f3a117ede2aad5ad"
    ):
        raise ValueError("source changed")
    source = {k: v for k, v in sw.load().items() if k[1] < 12}
    models = teachers(source)
    data = source | sw.parse(path.read_text().splitlines())
    months = [dict(m=m, panels=[]) for m in range(36, 48)]
    for s, m, i, r in sw.panels(data, False):
        months[m - 36]["panels"].append(
            dict(
                site=s,
                i=i,
                results=[assess(r, t, model) for t, model in enumerate(models)],
            )
        )
    tasks = [
        [p["results"][t] for month in months for p in month["panels"]] for t in [0, 1]
    ]
    n = len(tasks[0])
    counts = []
    for values in tasks:
        a = sum(v["adopt"] for v in values)
        q = a / n
        for v in values:
            x = v["loss"]
            x["matched"] = q * x["peer"] + (1 - q) * x["local"]
        counts.append(
            dict(
                adopt=a,
                help=sum(
                    v["adopt"] and v["loss"]["peer"] < v["loss"]["local"]
                    for v in values
                ),
                harm=sum(
                    v["adopt"] and v["loss"]["peer"] > v["loss"]["local"]
                    for v in values
                ),
                miss=sum(
                    not v["adopt"] and v["loss"]["peer"] < v["loss"]["local"]
                    for v in values
                ),
                beat_random=sum(
                    v["loss"]["choose"] < v["loss"]["random"] for v in values
                ),
            )
        )
    primary = ["random", "local", "peer", "matched"]
    rng = Random(38106)
    draws = [rng.choices(range(12), k=12) for _ in range(5000)]
    stats = {}
    for k in primary + ["blend", "refit", "oracle"]:
        pairs = [
            [
                fmean(
                    p["results"][t]["loss"][k] - p["results"][t]["loss"]["choose"]
                    for p in m["panels"]
                )
                for t in (0, 1)
            ]
            for m in months
        ]
        by_task = [fmean(c) for c in zip(*pairs, strict=True)]
        g = list(map(fmean, pairs))
        values = sorted(fmean(g[j] for j in draw) for draw in draws)
        stats[k] = dict(
            gain=fmean(g),
            by_task=by_task,
            ci=[values[124], values[4874]],
            passes=pass_gain(by_task),
        )
    passed = all(stats[k]["passes"] for k in primary) and all(
        10 <= c["adopt"] <= n - 10 for c in counts
    )
    return dict(
        summary=dict(
            panels=n,
            counts=counts,
            stats=stats,
            passed=passed,
            practical=passed and stats["blend"]["passes"] and stats["refit"]["passes"],
        ),
        models=[[round(x, 10) for x in v] for v in models],
        months=months,
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--extract"]:
        print(*extract(Path(sys.argv[2])), sep="\n")
    else:
        print(json.dumps(run(), indent=2))
