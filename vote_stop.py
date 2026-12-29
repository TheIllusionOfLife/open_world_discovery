"""Stop verification exactly once no remaining outcomes can flip a vote."""

from collections import Counter
from fractions import Fraction as F
from math import comb
from statistics import mean
import json
import disputed_days as d
import cold_probe as c
from sounding_choice import ROOT, read

SITES = [91285, 72201, 72357, 72493, 72694, 72403, 72528, 72293, 72520, 72645]
SHA = "a8e06057ce64c76b6224ce347edde599dbb8add2bb87c84eb47c406a42af791c"
CONTROL = ("chrono", "width", "random", "disputes")


def vote(pair, y):
    a, b = pair
    return int(b == y) - int(a == y)


def bounds(book, h):
    pair = d.screen(book, h)
    proxy = vote(pair, min((100, 70, 50), key=h.__getitem__))
    v = [proxy, *(vote(pair, q) for q in (300, 250, 200, 150))]
    return min(v), max(v), proxy


def initial(cases):
    return sum(z[0] for z in cases), sum(z[1] for z in cases)


def verify(cases, order, query):
    lo, hi = initial(cases)
    asked = []
    for i in order:
        if not lo <= 0 < hi:
            break
        a, b, _ = cases[i]
        value = query(i)
        if not a <= value <= b:
            raise ValueError("vote outside bounds")
        lo += value - a
        hi += value - b
        asked.append([i, value, lo, hi])
    if lo <= 0 < hi:
        raise ValueError("unresolved")
    return lo > 0, len(asked), asked


def expected(cases, values):
    # Every subset of equal size is equally likely as a prefix of a random order.
    lo, hi = initial(cases)
    states = Counter({(0, lo, hi): 1})
    for (a, b, _), v in zip(cases, values, strict=True):
        for (k, x, y), n in list(states.items()):
            states[k + 1, x + v - a, y + v - b] += n
    return sum(
        (F(n, comb(len(cases), k)) for (k, x, y), n in states.items() if x <= 0 < y),
        F(0),
    )


def audit(book, profiles):
    cases = [bounds(book, h) for h in profiles]
    proxy = sum(t[2] for t in cases) > 0
    active = [i for i, t in enumerate(cases) if t[0] != t[1]]

    def priority(i):
        a, b, x = cases[i]
        return a - x if proxy else x - b

    orders = dict(
        directed=sorted(active, key=priority),
        chrono=active,
        width=sorted(active, key=lambda i: cases[i][0] - cases[i][1]),
    )
    pairs = [d.screen(book, h) for h in profiles]

    def query(i):
        return vote(pairs[i], c.target(profiles[i]))

    res = {k: verify(cases, order, query) for k, order in orders.items()}
    # Only for independent scoring of certificates and omitted random orders.
    truth = [query(i) for i in range(len(cases))]
    net = sum(truth)
    if not all(a <= y <= b for (a, b, _), y in zip(cases, truth)) or any(
        sign != (net > 0) or any(not x <= net <= y for _, _, x, y in trace)
        for sign, n, trace in res.values()
    ):
        raise ValueError("invalid certificate")
    costs = {k: r[1] for k, r in res.items()}
    costs.update(
        random=expected([cases[i] for i in active], [truth[i] for i in active]),
        disputes=sum(a != b for a, b in pairs),
    )
    return dict(
        n=len(profiles),
        active=len(active),
        proxy=proxy,
        net=net,
        decision=res["directed"][0],
        initial=initial(cases),
        cost=costs,
        trace=res["directed"][2],
    )


def data():
    return read(ROOT / "vote_stop.csv", SHA, [(i, 2024, 2025) for i in SITES])


def run():
    book = c.fit(c.load()[0])
    reports = {}
    for i, rows in zip(SITES, data(), strict=True):
        if any(day[4:6] not in ("06", "07", "08") for day, h in rows):
            raise ValueError("period")
        pilot = [h for day, h in rows if day.startswith("2024")]
        later = [h for day, h in rows if day.startswith("2025")]
        if min(len(pilot), len(later)) < 30:
            raise ValueError("coverage")
        r = audit(book, pilot)
        hits = [sum(d.screen(book, h)[j] == c.target(h) for h in later) for j in (0, 1)]
        r.update(
            later=len(later),
            hits=hits,
            proxy_hits=hits[r["proxy"]],
            actual_hits=hits[r["decision"]],
        )
        reports[i] = r

    def totals(items):
        return {k: sum(row["cost"][k] for row in items) for k in ("directed", *CONTROL)}

    counts = totals(reports.values())
    passed = all(
        counts[k] > 0
        and 100 * counts["directed"] <= counts[k] * (60 if k == "disputes" else 92)
        for k in CONTROL
    )
    return dict(
        summary=dict(
            n=sum(z["n"] for z in reports.values()),
            later=sum(z["later"] for z in reports.values()),
            purchases=counts,
            saving={
                k: float(1 - F(counts["directed"], counts[k])) if counts[k] else None
                for k in CONTROL
            },
            passed=passed,
            changed=[i for i, z in reports.items() if z["proxy"] != z["decision"]],
            accuracy={
                k: mean(r[k] / r["later"] for r in reports.values())
                for k in ("proxy_hits", "actual_hits")
            },
        ),
        omit={i: totals([r for j, r in reports.items() if j != i]) for i in reports},
        sites=reports,
    )


def render():
    return json.dumps(run(), separators=(",", ":"), default=float, allow_nan=False)


if __name__ == "__main__":
    print(render())
