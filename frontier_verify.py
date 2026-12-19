"""Recover only arithmetic cells and validate their ranking on development circuits."""

import json
import re
from statistics import mean
from frontier_consult import ROOT
from frontier_formula import freeze, select, lab, values


def extract(raw):
    first = "".join(raw.splitlines()[0].split()) if raw else ""
    m = re.match(r"sum\((.+?)forx,yingroups\)", first)
    return freeze(m[1]) if m else "0"


def verify(src, labs):
    pairs = [(values(r), select(src, r)) for r in labs]
    gain = mean(v[j] - v[0] for v, j in pairs)
    return dict(
        parent="0",
        candidate=src,
        gain=gain,
        accepted=gain > 0,
        policy=src if gain > 0 else "0",
    )


def skew(r):
    return list(r) + [r[0]] * 4


def eval_one(p, r, shift, adapt):
    actual = skew(r) if shift else r
    return values(actual)[select(p, actual if adapt else r)]


def run():
    archive = []
    for x in map(
        json.loads, (ROOT / "frontier_formula.jsonl").read_text().splitlines()
    ):
        i, a = x["key"].split("/")
        src = extract(x["raw"])
        dev = [lab("circuit", f"check/{i}/{t}") for t in range(8)]
        archive.append(dict(block=int(i), arm=a, **verify(src, dev)))
    for entry in archive:
        i = entry["block"]
        labs = [lab(("cell", "threshold")[t % 2], f"prior/{i}/{t}") for t in range(10)]
        p = entry["policy"]
        entry["scores"] = {
            k: mean(eval_one(code, r, shift, adapt) for r in labs)
            for k, code, shift, adapt in [
                ("frozen", "0", False, False),
                ("stored", entry["candidate"], False, False),
                ("checked", p, False, False),
                ("stale", p, True, False),
                ("adapted", p, True, True),
                ("bound", "max(x,y)", True, True),
            ]
        }
    return dict(
        accepted=sum(e["accepted"] for e in archive),
        summary={
            a: {
                k: mean(x["scores"][k] for x in archive if x["arm"] == a)
                for k in archive[0]["scores"]
            }
            for a in sorted({x["arm"] for x in archive})
        },
        archive=archive,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
