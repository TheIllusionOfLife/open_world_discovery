"""Fully cross response codes on new wine panels with and without advice."""

from dataclasses import replace
from functools import cache
from itertools import permutations, combinations
from statistics import median
import json
import sys
import gemma_horizon as h

ROOT = h.LOG.parent
STARTS = ((108, 120, 168, 180, 192, 216), (96, 108, 120, 156, 168, 192))
CODES = ("00", "01", "10")


def available(color, start):
    ref, source, _, _ = h.partition(color)
    cuts = [median(r[j] for r in ref) for j in range(11)]
    for i in range(start, len(source) - 11, 12):
        if i in h.SKIP[color]:
            continue
        block = [
            tuple(int(r[j] >= t) for j, t in enumerate(cuts))
            for r in source[i : i + 12]
        ]
        if p := h.panel(block):
            yield dict(color=color, start=i, **p)


@cache
def panels():
    out = []
    for color, wanted in zip(("red", "white"), STARTS, strict=True):
        source = available(color, 96)
        part = [next(source) for _ in wanted]
        if tuple(p["start"] for p in part) != wanted:
            raise ValueError("panel drift")
        out.extend(part)
    return out


def boards(p, i):
    b = h.display(p, i, 0)
    return [
        replace(b, codes=tuple(labels[b.columns.index(j)] for j in range(3)))
        for labels in permutations(CODES)
    ]


def score(p, bs, raw):
    chosen = [b.codes.index(v) for b, v in zip(bs, raw, strict=True)]

    def pairs(unchanged):
        return [
            (i, j)
            for i, j in combinations(range(6), 2)
            if bs[i].codes.index(unchanged) == bs[j].codes.index(unchanged)
        ]

    def switches(code):
        return sum(chosen[i] != chosen[j] for i, j in pairs(code))

    return dict(
        hit=raw.count("01"),
        swap=switches("10"),
        other=switches("01"),
        track=sum(raw[i] == raw[j] == "01" for i, j in pairs("10")),
        opt=chosen.count(p["roles"][0]),
        mode=max(chosen.count(j) for j in range(3)),
        value=sum(p["best"][j] for j in chosen),
    )


def accept(rule, solo, rs, ss):
    return rule >= 48 and rule - solo >= 12 and rs - ss >= 6


def compare(groups):
    def total(a):
        return {k: sum(g[a][k] for g in groups) for k in groups[0][a]}

    def wlt(k):
        delta = [g["rule"][k] - g["solo"][k] for g in groups]
        return [sum(d > 0 for d in delta), sum(d < 0 for d in delta), delta.count(0)]

    return dict(
        solo=total("solo"),
        rule=total("rule"),
        wlt={k: wlt(k) for k in groups[0]["solo"]},
    )


def ask_pair(ask, b, i, j):
    return {
        a: ask(b.prompt("No advice" if a == "solo" else h.PROTOCOL["rule"]), a)
        for a in h.ARMS[:: (-1) ** (i + j)]
    }


def run(ask):
    layout = [boards(p, i) for i, p in enumerate(panels())]
    choices = [
        [ask_pair(ask, b, i, j) for j, b in enumerate(bs)]
        for i, bs in enumerate(layout)
    ]
    repeats = [ask_pair(ask, bs[i % 6], i, i % 6) for i, bs in enumerate(layout)]
    raw = dict(choices=choices, repeats=repeats)
    n = sum(
        x not in CODES
        for row in [*choices, repeats]
        for pair in row
        for x in pair.values()
    )
    if n:
        return dict(summary=dict(missing=n, valid=168 - n, passed=None))
    results = []
    for i, p in enumerate(panels()):
        group = {}
        for a in h.ARMS:
            seq = [v[a] for v in choices[i]]
            group[a] = dict(
                **score(p, layout[i], seq), noise=int(seq[i % 6] != repeats[i][a])
            )
        results.append(group)
    summary = compare(results)
    s, r = summary["solo"], summary["rule"]
    summary.update(
        passed=accept(r["hit"], s["hit"], r["swap"], s["swap"]),
        above_noise=r["swap"] > 3 * r["noise"],
    )
    return dict(
        summary=summary,
        colors=[compare(results[:6]), compare(results[6:])],
        results=results,
        **raw,
    )


def replay(stem, study, live=False):
    if live:
        h.check_model()
    log = h.Record(ROOT / (stem + ".jsonl"), live)
    report = study(log.ask)
    if log.i != len(log.rows):
        raise ValueError("extra responses")
    if report["summary"]["passed"] is None:
        return json.dumps(report, separators=(",", ":"))
    for totals in log.totals.values():
        totals["seconds"] = round(totals["seconds"], 4)
    return json.dumps(
        dict(**report, usage=log.totals), separators=(",", ":"), allow_nan=False
    )


def render(live=False):
    return replay("code_rotation", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
