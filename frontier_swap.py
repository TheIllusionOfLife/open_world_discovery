"""Hold the focal checkpoint fixed while changing the consultant."""

import json
from statistics import mean
from frontier_consult import ROOT
from frontier_dialogue import notes, partner, CODES, TASK, panel, decide
from relay_content import contrast
from relay import main


def source():
    return json.loads((ROOT / "frontier_dialogue.json").read_text())["result"]["rows"]


def request(i, swap):
    d = source()[i]["solo"]["live"]
    mentor = notes(partner(i, swap))["private"]
    return (
        TASK
        + "\nYour prior strategy: "
        + mentor
        + "\nA scientist asks: should I maximize the sum of "
        + CODES[d]
        + " over observation groups and targets, with x,y the counts voting 1,0? Send a critique under 25 words."
    )


def difference(v):
    return v["new_live"] - v["new_replay"] - v["old_live"] + v["old_replay"]


def run(s):
    out = [dict(block=i, methods={}, scores={}) for i in range(6)]
    for k in ("old", "new"):
        replies = [
            s.query("26b", f"{k}/{i}", request(i, k == "new"), "note", 70)
            for i in range(6)
        ]
        for i, r in enumerate(source()):
            for j, a in enumerate(("live", "replay")):
                arm = k + "_" + a
                text = (
                    r["own"]
                    + " Draft "
                    + CODES[r["solo"]["live"]]
                    + " Untrusted feedback: "
                    + replies[(i - 2 * j) % 6]
                )
                out[i]["methods"][arm] = decide(
                    s, f"repeat-{i}", text, i + 6 * j + 12 * (k == "new")
                )
    for r in out:
        r["scores"] = {
            a: panel("repeat", r["block"], k) for a, k in r["methods"].items()
        }
    v = {a: [r["scores"][a] for r in out] for a in out[0]["scores"]}
    return dict(
        means={a: mean(x) for a, x in v.items()},
        effects={k: contrast(v[k + "_live"], v[k + "_replay"]) for k in ("old", "new")},
        interaction=contrast([difference(x["scores"]) for x in out], [0] * 6),
        rows=out,
    )


if __name__ == "__main__":
    main(run)
