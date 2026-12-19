"""Counterbalance the deployment menu and audit archived nonlinear forecasts."""

from collections import Counter
from itertools import permutations
from statistics import mean
import re
import json
from random import Random
from frontier_second import ROOT, TEST, prompt, BUNDLES, outputs as outputs
from relay import main
from relay_content import contrast

ORDERS = list(permutations(range(3)))
ARMS = ["before", "private2", "static2", "replay2", "live2", "facts2"]


def expected(t):
    match = re.fullmatch(
        r"([1-5])\*(x\*x|x\*y|y\*y|min\(x,y\)|max\(x,y\))\+([1-5])\*([xy])", t
    )
    if not match:
        raise ValueError(t)
    a, f, b, d = match.groups()
    return [
        int(a)
        * {
            "x*x": x * x,
            "y*y": y * y,
            "x*y": x * y,
            "min(x,y)": min(x, y),
            "max(x,y)": max(x, y),
        }[f]
        + int(b) * (x if d == "x" else y)
        for x, y in TEST
    ]


def audit_case(t, v):
    return mean(x == y for x, y in zip(expected(t), v, strict=True))


def run(s):
    rows = json.loads((ROOT / "frontier_second.json").read_text())["result"]["policies"]
    blocks = []
    for r in rows:
        i = r["block"]
        paths = {a: [] for a in ARMS}
        for j, p in enumerate(ORDERS):
            menu = "\n".join(
                a + " " + str(BUNDLES[t]) for a, t in zip("ABC", p, strict=True)
            )
            for a in Random(f"audit/{i}/{j}").sample(ARMS, len(ARMS)):
                q = prompt(r["notes"][a]) + "\n" + menu + "\nReturn A, B or C."
                c = s.query("26b", f"{i}/{j}/{a}", q, "json")
                if c is None:
                    raise ValueError("invalid choice")
                paths[a].append(c)
        scores = []
        for z in r["labs"]:
            v = [audit_case(z["truth"], x["values"]) for x in z["actions"]]
            if v != [x["accuracy"] for x in z["actions"]]:
                raise ValueError("score mismatch")
            scores.append(v)
        result = {}
        for a, letters in paths.items():
            selected = [p["ABC".index(c)] for p, c in zip(ORDERS, letters, strict=True)]
            v = [vals[k] for vals in scores for k in selected]
            result[a] = dict(
                letters=letters, selected=selected, accuracy=mean(v), perfect=v.count(1)
            )
        blocks.append(result)
    d = {a: [b[a]["accuracy"] for b in blocks] for a in ARMS}
    return dict(
        summary={
            a: dict(
                accuracy=mean(d[a]),
                live_minus=contrast(d["live2"], d[a]),
                letters=Counter(c for b in blocks for c in b[a]["letters"]),
                stable=sum(len(set(b[a]["selected"])) == 1 for b in blocks),
            )
            for a in ARMS
        },
        blocks=blocks,
    )


if __name__ == "__main__":
    main(run)
