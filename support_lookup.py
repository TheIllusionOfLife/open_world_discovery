"""Decouple record lookup from proposing a measurement, with fresh paired displays."""

import json
import sys
from statistics import mean
from itertools import permutations
from audit_recipient import design, best, prompt, value, render as prior
from route_memory import ROOT as ROOT, replay

NAMES = (("gauge", "circuit", "valve"), ("carbon", "glass", "clay"))


def fresh():
    return [
        list(zip(names, [10 - n if flip else n for n in xs], strict=True))
        for names in NAMES
        for xs in permutations((2, 7, 9))
        for flip in (0, 1)
    ]


def lookup(g):
    return (
        prompt(g, "true").rsplit("\n", 1)[0]
        + "\nWhich system has the lowest reported support for its stored rule? Return only its name."
    )


def accept(rescue, loss, opt, diffs):
    return (
        rescue >= 10
        and loss <= 2
        and opt >= 18
        and min(diffs) > 0
        and mean(diffs) >= 0.015 - 1e-12
    )


def stats(rows):
    def gain(rs):
        return mean(r["scores"]["lookup"] - r["scores"]["choice"] for r in rs)

    actions = ("choice", "lookup")
    return dict(
        accuracy={a: mean(r["scores"][a] for r in rows) for a in rows[0]["scores"]},
        optimal={a: sum(r[a] == r["key"] for r in rows) for a in actions},
        changed=sum(r["choice"] != r["lookup"] for r in rows),
        rescue=sum(r["choice"] != r["key"] == r["lookup"] for r in rows),
        loss=sum(r["lookup"] != r["key"] == r["choice"] for r in rows),
        blocks=[gain(rows[:12]), gain(rows[12:])],
        by_position=[gain([r for r in rows if r["pos"] == j]) for j in range(3)],
        missing=sum(not r[a] for r in rows for a in actions),
    )


def run(ask):
    log = prior()
    if log != (ROOT / "audit_recipient.json").read_text().strip():
        raise ValueError("prior mismatch")
    old = json.loads(log)["rows"]
    rows = []
    for i, g in enumerate(design() + fresh()):
        menu = sorted(s for s, n in g)
        ans = {}
        if i < 24:
            if [list(t) for t in g] != old[i]["g"]:
                raise ValueError("prior display")
            ans["choice"] = old[i]["picks"]["true"]
            order = ["lookup"]
        else:
            order = ["lookup", "choice"][:: (-1) ** i]
        for a in order:
            x = ask(a, lookup(g) if a == "lookup" else prompt(g, "true"), menu)
            ans[a] = x if x in menu else ""
        key = best(g)
        pos = next(j for j, t in enumerate(g) if t[0] == key)
        strong = max(g, key=lambda t: abs(t[1] - 5))[0]
        scores = {a: value(g, x) for a, x in ans.items()}
        scores.update(
            first=value(g, g[0][0]),
            min=value(g, key),
            strong=value(g, strong),
            none=value(g, ""),
            uniform=mean(value(g, s) for s in menu),
        )
        rows.append(dict(**ans, g=g, key=key, pos=pos, scores=scores))
    a, b = stats(rows[:24]), stats(rows[24:])
    ok = (
        accept(a["rescue"], a["loss"], b["optimal"]["lookup"], b["blocks"])
        if a["missing"] + b["missing"] <= 2
        else None
    )
    return dict(summary=dict(passed=ok, old=a, new=b), rows=rows)


def render(live=False):
    return replay("support_lookup", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
