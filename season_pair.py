"""A two-band calendar transferred to new site-months."""

from collections import Counter
from fractions import Fraction as F
import json
from statistics import mean
import cold_probe as c
import site_pair as p
import latitude_rule as lat
from sounding_choice import ROOT, read

IDS = [91285, 72201, 72357, 70261, 72293, 72797, 72520, 72493, 72694, 72403, 72528]
LAT = (
    19.7183,
    24.5531,
    35.1808,
    64.8161,
    32.8333,
    47.9339,
    40.5167,
    37.7444,
    44.9092,
    38.9500,
    42.9411,
)
SHA = "9d914bf0e08339b76477c780086a57e804c2fdcac9853fa4123a5ef384c20ff9"
M = range(1, 13)
K = ("static", "pooled", "rotated", "swapped")


def season(m):
    return m % 12 // 3


def group(book, rows):
    out = {i: dict(hits=Counter(), n=0) for i in M}
    for d, h in rows:
        z = out[int(d[4:6])]
        z["hits"].update(p.outcomes(book, h)[1])
        z["n"] += 1
    return out


def table(data):
    if any(set(r) != set(M) for r in data):
        raise ValueError("incomplete months")

    def best(t):
        def acc(q):
            return mean(r[m][q] for r in data for m in M if season(m) == t)

        return max(p.SECOND, key=acc)

    return [best(i) for i in range(4)]


def train(book):
    donors = (
        read(ROOT / "site_pair.csv", p.SHA, [(i, 2024, 2025) for i in p.SITES])
        + lat.load_sites()
    )
    bands = {0: [], 70: [], 200: []}
    for rows, x in zip(
        donors,
        (
            30.4839,
            32.835,
            36.0981,
            39.0722,
            44.8497,
            47.6806,
            55.0389,
            61.1567,
            *lat.LAT,
        ),
        strict=True,
    ):
        g = group(book, [(d, h) for d, h in rows if d[:4] == "2024"])
        a = {m: {q: F(z["hits"][q], z["n"]) for q in p.SECOND} for m, z in g.items()}
        bands[lat.geo(x)].append(a)
        bands[0].append(a)
    return {k: table(v) for k, v in bands.items()}


def actions(g, t, a):
    return dict(
        region=a[g][t],
        static=g,
        pooled=a[0][t],
        rotated=a[g][(t + 2) % 4],
        swapped=a[270 - g][t],
    )


def sites():
    return read(ROOT / "season_pair.csv", SHA, [(s, 2025, 2026) for s in IDS])


def run():
    book = c.fit(c.load()[0])
    a = train(book)
    values = {}
    diff = Counter()
    allrows = {}
    for i, x, rows in zip(IDS, LAT, sites(), strict=True):
        if not all("20251201" <= d < "20261201" for d, _ in rows):
            raise ValueError("period")
        g = group(book, rows)
        if min(z["n"] for z in g.values()) < 15:
            raise ValueError("coverage")
        v = {m: {q: F(z["hits"][q], z["n"]) for q in p.SECOND} for m, z in g.items()}
        best = max(p.SECOND, key=lambda q: mean(z[q] for z in v.values()))
        opt = table([v])
        for m, z in g.items():
            j = season(m)
            u = actions(lat.geo(x), j, a)
            diff.update({k: int(u[k] != u["region"]) for k in K})
            u.update(best=best, season_best=opt[j])
            z["actions"] = u
            values[i, m] = {k: v[m][q] for k, q in u.items()}
        allrows[i] = g

    def comparison(val):
        return {k: float(mean(row["region"] - row[k] for row in val)) for k in K}

    acc = {k: mean(v[k] for v in values.values()) for k in values[IDS[0], 1]}
    by_day = {
        k: float(
            mean(
                F(
                    sum(z["hits"][z["actions"][k]] for z in g.values()),
                    sum(z["n"] for z in g.values()),
                )
                for g in allrows.values()
            )
        )
        for k in acc
    }
    passed = all(
        acc["region"] - acc[k] >= F(d, 1000)
        for k, d in zip(K, [5, 5, 10, 10], strict=True)
    )
    return dict(
        summary=dict(
            n=sum(z["n"] for g in allrows.values() for z in g.values()),
            calendar=a,
            accuracy={k: float(v) for k, v in acc.items()},
            gains=comparison(values.values()),
            different=diff,
            by_day=by_day,
            passed=passed,
        ),
        by_site={i: comparison([values[i, m] for m in M]) for i in IDS},
        seasons=[
            comparison([v for (_, m), v in values.items() if season(m) == j])
            for j in range(4)
        ],
        omit={
            s: comparison([v for (i, _), v in values.items() if i != s]) for s in IDS
        },
        months=allrows,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
