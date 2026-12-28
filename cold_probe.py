"""Two-step identification of the lowest temperature among seven levels."""

from bisect import bisect_right
from collections import Counter, defaultdict
from itertools import permutations
import json
from random import Random
from statistics import fmean
from typing import NamedTuple
from sounding_choice import ROOT, load, read

Q = (300, 250, 200, 150, 100, 70, 50)
B = range(8)
PAIRS = tuple(permutations(Q, 2))
SITES = (72293, 72797, 72520, 72645)
SHA = "61297ae291b535c88de8a5106ae3171ea85af0791d4956825c812d1610729b63"
MONTHS = [f"{y}{m:02}" for y in (2022, 2023) for m in range(1, 13)]
KEYS = ("fixed", "greedy", "broken", "hindsight")


def target(h):
    return min(Q, key=h.__getitem__)


class Book(NamedTuple):
    cuts: dict
    first: dict
    decoder: dict
    support: dict
    second: dict
    root: int
    greedy: int
    fixed: tuple

    def encode(self, q, x):
        return bisect_right(self.cuts[q], x)

    def choose(self, h, q):
        i = self.encode(q, h[q])
        r = self.second[q, i]
        return q, r, self.decoder[q, r, i, self.encode(r, h[r])]


def fit(source):
    cuts = {}
    for q in Q:
        values = sorted(h[q] for _, h in source)
        cuts[q] = [values[len(values) * j // 8] for j in range(1, 8)]
    first_counts = defaultdict(Counter)
    cells = defaultdict(Counter)
    prior = Counter()
    for _, h in source:
        y = target(h)
        prior[y] += 1
        bins = {q: bisect_right(cuts[q], h[q]) for q in Q}
        for q in Q:
            first_counts[q, bins[q]][y] += 1
        for q, r in PAIRS:
            cells[q, r, bins[q], bins[r]][y] += 1
    first, decoder, support, second = {}, {}, {}, {}
    now, later, pair = Counter(), Counter(), Counter()
    for q in Q:
        for i in B:
            count = first_counts[q, i]
            first[q, i] = max(Q, key=(count or prior).__getitem__)
            now[q] += count[first[q, i]]
            gains = {}
            for r in Q:
                if q == r:
                    continue
                gains[r] = 0
                for j in B:
                    cell = q, r, i, j
                    c = cells[cell]
                    decoder[cell] = max(Q, key=c.__getitem__) if c else first[q, i]
                    support[cell] = sum(c.values())
                    gains[r] += c[decoder[cell]]
                pair[q, r] += gains[r]
            second[q, i] = max(gains, key=gains.get)
            later[q] += max(gains.values())
    return Book(
        cuts,
        first,
        decoder,
        support,
        second,
        max(Q, key=later.__getitem__),
        max(Q, key=now.__getitem__),
        max(PAIRS, key=pair.__getitem__),
    )


def broken(frequencies, correct):
    return sum(n * correct[r] for r, n in frequencies.items()) / sum(
        frequencies.values()
    )


def assess(book, sample):
    rows = []
    totals = Counter()
    freq = defaultdict(Counter)
    ties = 0
    q = book.root
    for day, h in sample:
        month = day[:6]
        _, r, p = book.choose(h, q)
        _, g, pg = book.choose(h, book.greedy)
        freq[month][r] += 1
        y = target(h)
        ties += sum(h[a] == h[y] for a in Q) > 1
        x = {a: book.encode(a, h[a]) for a in Q}
        flags = {(a, b): int(book.decoder[a, b, x[a], x[b]] == y) for a, b in PAIRS}
        totals.update(flags)
        scores = dict(
            search=int(p == y),
            greedy=int(pg == y),
            fixed=flags[book.fixed],
            first=int(book.first[q, x[q]] == y),
            immediate=int(book.first[book.greedy, x[book.greedy]] == y),
        )
        assert (
            scores["search"] == flags[q, r]
            and scores["greedy"] == flags[book.greedy, g]
        )
        rows.append((month, r, scores, flags, book.support[q, r, x[q], x[r]]))
    best = max(PAIRS, key=totals.__getitem__)
    paired = {k: [0, 0, 0] for k in KEYS if k != "broken"}
    groups = defaultdict(Counter)
    for m, r, s, v, n in rows:
        wins = {b: v[q, b] for b in Q if b != q}
        s.update(
            hindsight=v[best], broken=broken(freq[m], wins), oracle=max(wins.values())
        )
        for k, c in paired.items():
            diff = s["search"] - s[k]
            c[{1: 0, -1: 1, 0: 2}[diff]] += 1
        groups[m].update(s)
        groups[m].update(n=1, empty=int(n == 0), mixed=int(len(freq[m]) > 1))
    return dict(
        n=len(rows),
        ties=ties,
        best=best,
        pairs=paired,
        months=groups,
        actions=freq,
        accuracy={k: fmean(s[k] for _, _, s, _, _ in rows) for k in rows[0][2]},
        empty=sum(n == 0 for *_, n in rows),
        mixed=sum(x["mixed"] for x in groups.values()),
    )


def boot(data, months, keys, ref, seed):
    """Jointly resample calendar months and recompute equally weighted site contrasts."""
    rng = Random(seed)
    samples = {k: [] for k in keys}
    for _ in range(2000):
        while True:
            draws = rng.choices(months, k=len(months))
            rows = [[site.get(m, {"n": 0}) for m in draws] for site in data]
            ns = [sum(v["n"] for v in site) for site in rows]
            if min(ns) > 0:
                break
        for k in keys:
            samples[k].append(
                fmean(
                    sum(v.get(ref, 0) - v.get(k, 0) for v in site) / n
                    for site, n in zip(rows, ns)
                )
            )
    return {k: [sorted(v)[i] for i in (49, 1949)] for k, v in samples.items()}


def test_sites():
    return read(ROOT / "probe_00.csv", SHA, [(s, 2022, 2023) for s in SITES])


def run():
    book = fit(load()[0])
    sites = {}
    for site, rows in zip(SITES, test_sites(), strict=True):
        if len(rows) < 300 or sorted({d[:6] for d, _ in rows}) != MONTHS:
            return dict(summary={"insufficient": site})
        sites[site] = assess(book, rows)
    gains = {
        k: [a["search"] - a[k] for a in (r["accuracy"] for r in sites.values())]
        for k in KEYS
    }
    mean = {k: fmean(v) for k, v in gains.items()}
    wins = {k: sum(x > 0 for x in v) for k, v in gains.items()}
    missed = []
    for k, t in zip(KEYS, (0.05, 0.03, 0.03)):
        if mean[k] < t:
            missed.append(k + "_margin")
        if wins[k] < 3:
            missed.append(k + "_sites")
    if mean["hindsight"] <= 0:
        missed.append("hindsight_margin")
    accuracy = [v["accuracy"] for v in sites.values()]
    return dict(
        summary=dict(
            n=sum(r["n"] for r in sites.values()),
            gains=mean,
            wins=wins,
            passed=not missed,
            missed=missed,
            accuracy={k: fmean(a[k] for a in accuracy) for k in accuracy[0]},
            posthoc_site_choice_ceiling=fmean(
                max(a["search"], a["fixed"]) - a["hindsight"] for a in accuracy
            ),
        ),
        by_site={
            site: {"best": v["best"], "accuracy": v["accuracy"]}
            for site, v in sites.items()
        },
        rule=[
            book.root,
            book.greedy,
            book.fixed,
            [book.second[book.root, i] for i in B],
        ],
        sites=sites,
        gains=gains,
        omit={
            k: [fmean(v[:i] + v[i + 1 :]) for i in range(len(v))]
            for k, v in gains.items()
        },
        intervals=boot(
            [r["months"] for r in sites.values()], MONTHS, KEYS, "search", 407
        ),
    )


def render():
    return json.dumps(run(), separators=(",", ":"), allow_nan=False)


if __name__ == "__main__":
    print(render())
