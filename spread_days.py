"""Grouping four validations at fixed marginal clock and date exposure."""

import csv
import json
from statistics import mean
import air_lessons as air

ROOT = air.DATA.parent


def dates(values):
    days = [values[i : i + 4] for i in range(0, len(values), 4)]
    return [[tuple(map(int, x)) for x in day] for day in days if "-" not in day]


def pick(days, i, spread):
    n = len(days)
    return [days[(i + (n * j // 4 if spread else 0)) % n][j] for j in range(4)]


def votes(days, spread):
    return [sum(pick(days, i, spread)) for i in range(len(days))]


def schedule(days, spread):
    margins = votes(days, spread)
    info = sum(abs(x) for i in range(len(days)) for x in pick(days, i, spread))
    return dict(
        wins=sum(x > 0 for x in margins),
        ties=margins.count(0),
        info=info,
        margins=margins,
    )


def nominate(rows, k):
    return max(range(1, 5), key=lambda j: sum(x[j] == x[k] for x in rows))


def case(site, k, local_rows, peer_rows, days, test):
    a = nominate(local_rows, k)
    b = nominate(peer_rows, k)
    if a == b:
        # A single nomination implies structural zero margins, not observed ties.
        full = 0
        results = {
            name: dict(wins=0, ties=len(days), info=0, margins=[0] * len(days))
            for name in ("spread", "cluster")
        }
    else:
        signs = [[(r[b] == r[k]) - (r[a] == r[k]) for r in day] for day in days]
        full = int(sum(map(sum, signs)) > 0)
        results = {
            name: schedule(signs, name == "spread") for name in ("spread", "cluster")
        }
        if results["spread"]["info"] != results["cluster"]["info"]:
            raise ValueError("different exposure")
    local, peer = [sum(x[j] == x[k] for x in test) for j in (a, b)]
    choices = {s: q["wins"] / len(days) for s, q in results.items()} | dict(
        local=0, peer=1, full=full, best=int(peer > local)
    )
    scores = {s: (local + p * (peer - local)) / len(test) for s, p in choices.items()}
    return dict(
        site=site,
        k=k,
        local=a,
        peer=b,
        diff=a != b,
        full=full,
        n=len(days),
        **results,
        future=[local, peer, len(test)],
        scores=scores,
        prob=choices,
    )


def rounds(limit=16):
    data = air.load()
    months = sorted(data)
    with air.DATA.open() as f:
        raw = {
            (x["month"], x["station"]): x["windows"].split() for x in csv.DictReader(f)
        }
    result = []
    for i in range(0, 3 * limit, 3):
        u, v, w = months[i : i + 3]
        cases = []
        skipped = []
        for site in sorted(data[u]):
            local = data[u][site]
            peer = [r for s in data[u] if s != site for r in data[u][s]]
            days = dates(raw[v, site])
            future = data[w][site]
            if not local or not peer or len(days) < 8 or not future:
                skipped.append([site, len(local), len(peer), len(days), len(future)])
                continue
            for k in (5, 6):
                cases.append(case(site, k, local, peer, days, future))
        result.append(dict(first=u, skipped=skipped, cases=cases))
    return result


def accept(fidelity, gain):
    return None if fidelity is None else fidelity >= 0.03 and gain >= 0.001


def avg(items):
    return mean(items) if items else None


def summarize(blocks):
    if not blocks or any(not b["cases"] for b in blocks):
        return dict(passed=None, reason="empty round")
    cases = [x for b in blocks for x in b["cases"]]
    disputes = [x for x in cases if x["diff"]]

    def compare(k=None):
        return [
            mean(
                x["scores"]["spread"] - x["scores"]["cluster"]
                for x in b["cases"]
                if k is None or x["k"] == k
            )
            for b in blocks
        ]

    acc = {
        a: mean(mean(x["scores"][a] for x in b["cases"]) for b in blocks)
        for a in cases[0]["scores"]
    }
    diffs = compare()
    fid = {
        a: avg([1 - abs(x["prob"][a] - x["full"]) for x in disputes])
        for a in ("spread", "cluster")
    }
    direction = {}
    for sign in (1, 0, -1):
        rows = (
            [
                x
                for x in disputes
                if (
                    x["scores"]["full"]
                    - x["scores"]["peer" if not x["full"] else "local"]
                )
                * sign
                > 0
            ]
            if sign
            else [x for x in disputes if x["future"][0] == x["future"][1]]
        )
        direction[str(sign)] = dict(
            count=len(rows),
            shift=avg([x["prob"]["spread"] - x["prob"]["cluster"] for x in rows]),
        )
    passed = accept(fid["spread"] - fid["cluster"] if disputes else None, mean(diffs))
    return dict(
        passed=passed,
        adopt=passed and acc["spread"] > max(acc["peer"], acc["local"]),
        cases=len(cases),
        disputes=len(disputes),
        fidelity=fid,
        accuracy=acc,
        gain=mean(diffs),
        direction=direction,
        ties={a: avg([x[a]["ties"] / x["n"] for x in disputes]) for a in fid},
        uptake={
            a: avg([x["prob"][a] for x in disputes])
            for a in ("spread", "cluster", "full")
        },
        gain_by_target=[mean(compare(k)) for k in (5, 6)],
        gains=diffs,
        wlt=[sum(x > 0 for x in diffs), sum(x < 0 for x in diffs), diffs.count(0)],
        leave=[(sum(diffs) - x) / (len(diffs) - 1) for x in (max(diffs), min(diffs))]
        if len(diffs) > 1
        else None,
        expected_informative=sum(x["spread"]["info"] / x["n"] for x in disputes),
        full_labels=sum(4 * x["n"] for x in disputes),
        scored=sum(x["future"][2] for x in cases),
    )


def run():
    blocks = rounds()[1:]
    return dict(summary=summarize(blocks), blocks=blocks)


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
