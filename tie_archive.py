"""Can older external outcomes resolve an inconclusive local check?"""

import csv
import json
from statistics import mean
from spread_days import air, case, dates, ROOT as ROOT


def archive(data, months, i, site):
    return [
        r
        for month in months[max(0, i - 6) : i]
        for s, rows in data[month].items()
        if s != site
        for r in rows
    ]


def rates(items):
    tied = [x for x in items if x["tie"]]
    if not tied:
        return 0, 0
    return mean(x["h"] for x in tied), sum(x["tie"] * x["h"] for x in tied) / sum(
        x["tie"] for x in tied
    )


def study(indices):
    data = air.load()
    months = sorted(data)
    with air.DATA.open() as f:
        complete = {
            (x["month"], x["station"]): x["windows"].split() for x in csv.DictReader(f)
        }
    blocks = []
    for i in indices:
        u, v, w = months[i : i + 3]
        cases = []
        coverage = {}
        for s, local in data[u].items():
            others = [x for name, t in data[u].items() if name != s for x in t]
            days = dates(complete[v, s])
            after = data[w][s]
            if not local or not others or len(days) < 8 or not after:
                continue
            hist = archive(data, months, i, s)
            coverage[s] = len(hist)
            for k in (5, 6):
                x = case(s, k, local, others, days, after)
                a, b = x["local"], x["peer"]
                margin = (
                    sum((r[b] == r[k]) - (r[a] == r[k]) for r in hist)
                    if x["diff"]
                    else 0
                )
                cases.append(
                    dict(
                        site=s,
                        target=k,
                        diff=x["diff"],
                        pair=[a, b],
                        n=len(days),
                        future=x["future"],
                        margin=margin,
                        h=int(margin > 0),
                        tie=x["cluster"]["ties"] / len(days) if x["diff"] else 0,
                        wins=x["cluster"]["wins"] / len(days),
                    )
                )
        rate, weighted = rates(cases)
        for x in cases:
            a, b, n = x["future"]
            prefs = dict(
                local=0,
                peer=1,
                rate=rate,
                weighted=weighted,
                history=x["h"],
                oracle=int(b > a),
            )
            x["pay"] = {
                name: (a + (x["wins"] + x["tie"] * p) * (b - a)) / n
                for name, p in prefs.items()
            } | dict(raw_local=a / n, raw_peer=b / n)
        blocks.append(
            dict(first=u, history=coverage, cases=cases, rate=rate, weighted=weighted)
        )
    return blocks


def accept(local, peer, rate, share, room):
    if room < 0.0005 or share is None:
        return None
    return min(local, peer) >= 0.0005 and rate > 0 and 0.1 <= share <= 0.9


def summarize(blocks):
    if not blocks or any(not b["cases"] for b in blocks):
        return dict(passed=None)
    rows = [x for b in blocks for x in b["cases"]]
    ds = [x for x in rows if x["diff"]]
    mass = sum(x["tie"] for x in ds)
    share = sum(x["tie"] * x["h"] for x in ds) / mass if mass else None

    def score(b, a, k=None):
        return mean(x["pay"][a] for x in b["cases"] if k is None or k == x["target"])

    acc = {a: mean(score(b, a) for b in blocks) for a in rows[0]["pay"]}
    gaps = {}
    for a in ("local", "peer", "rate", "weighted"):
        delta = [score(b, "history") - score(b, a) for b in blocks]
        gaps[a] = dict(
            mean=mean(delta),
            wlt=[sum(x > 0 for x in delta), sum(x < 0 for x in delta), delta.count(0)],
            by_target=[
                mean(score(b, "history", k) - score(b, a, k) for b in blocks)
                for k in (5, 6)
            ],
            leave=[
                (sum(delta) - x) / (len(blocks) - 1) for x in (max(delta), min(delta))
            ]
            if len(blocks) > 1
            else None,
        )
    room = acc["oracle"] - max(acc["local"], acc["peer"])
    passed = accept(*(gaps[a]["mean"] for a in ("local", "peer", "rate")), share, room)
    return dict(
        passed=passed,
        cases=len(rows),
        disputes=len(ds),
        capable=sum(x["tie"] > 0 for x in ds),
        mass=mass,
        share=share,
        accuracy=acc,
        room=room,
        gaps=gaps,
        archive_rows=sum(sum(b["history"].values()) for b in blocks),
        labels=4 * len(ds),
        full=sum(4 * x["n"] for x in ds),
        scored=sum(x["future"][2] for x in rows),
    )


def diagnostic(blocks):
    """Post hoc. Same tie mass by target and period, plus a fitted static shortcut."""
    if any(not b["cases"] for b in blocks):
        return None
    within = []
    static = []
    for b in blocks:
        cuts = {
            k: rates([x for x in b["cases"] if x["target"] == k])[1] for k in (5, 6)
        }

        def compare(x):
            p = x["pay"]
            return (
                p["history"] - p["local"] - cuts[x["target"]] * (p["peer"] - p["local"])
            )

        within.append(mean(map(compare, b["cases"])))
        static.append(
            mean(
                x["pay"]["history"] - x["pay"]["peer" if x["target"] == 5 else "local"]
                for x in b["cases"]
            )
        )
    return dict(within=mean(within), static=mean(static), rounds=within)


def run():
    blocks = study(range(13, 44, 3))
    return dict(summary=summarize(blocks), blocks=blocks, posthoc=diagnostic(blocks))


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
