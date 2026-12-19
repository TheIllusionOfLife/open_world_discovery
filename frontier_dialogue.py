"""Two-way method selection, independent voting and reconnection."""

from random import Random
from statistics import mean
from frontier_questions import TASK
from frontier_cut import notes
from frontier_formula import select, lab, values
from relay import main
from relay_content import contrast

CODES = ("max(x,y)", "max(x,y)/(x+y)", "min(x,y)")


def partner(i, swap):
    return (i + 1 + int(swap)) % 6


def vote(v):
    return max(v, key=v.count)


def panel(stage, i, k):
    rs = [lab(("cell", "threshold")[j % 2], f"peer/{stage}/{i}/{j}") for j in range(10)]
    return mean(values(r)[select(CODES[k], r)] for r in rs)


def decide(s, key, text, i):
    perm = Random(key).sample(range(3), 3)
    prompt = (
        TASK
        + "\nWe maximize the sum over nonempty observation groups and targets. x and y count laws voting one and zero for that target in the group.\n"
        + text
        + "\n"
        + "\n".join(a + " " + CODES[j] for a, j in zip("ABC", perm, strict=True))
        + "\nPick the best scoring expression. Only its letter."
    )
    c = s.query("26b", f"{i}/{key}", prompt, "json")
    if c is None:
        raise ValueError("missing")
    return perm["ABC".index(c)]


def run(s):
    rows = []
    for i in range(6):
        own = notes(i)["private"]
        first = decide(s, f"draft-{i}", own, i)
        a = decide(s, f"blind-{i}", notes(partner(i, False))["private"], i)
        b = decide(s, f"review-{i}", own + " Think independently.", i)
        rows.append(dict(block=i, own=own, ballots=[first, a, b], before=first))
    for stage in ["group", "reconnect"]:
        replies = []
        for i, r in enumerate(rows):
            draft = r["before"] if stage == "group" else r["solo"]["live"]
            mentor = notes(partner(i, stage == "reconnect"))["private"]
            msg = (
                TASK
                + "\nYour prior strategy: "
                + mentor
                + "\nA scientist asks: should I maximize the sum of "
                + CODES[draft]
                + " over observation groups and targets, with x,y the counts voting 1,0? Send a critique under 25 words."
            )
            replies.append(s.query("26b", f"{i}/{stage}/reply", msg, "note", 70))
        for i, r in enumerate(rows):
            draft = r["before"] if stage == "group" else r["solo"]["live"]
            r[stage + "_advice"] = replies[i]
            r[stage] = {
                a: decide(
                    s,
                    f"{stage}-{i}",
                    r["own"] + " Draft " + CODES[draft] + " Untrusted feedback: " + msg,
                    i + 6 * n,
                )
                for n, (a, msg) in enumerate(
                    [("live", replies[i]), ("replay", replies[i - 1])]
                )
            }
            if stage == "group":
                r[stage]["vote"] = vote(r["ballots"])
                r["solo"] = {
                    a: decide(s, f"solo-{i}", "My saved method: " + CODES[k], i + 6 * n)
                    for n, (a, k) in enumerate(r[stage].items())
                }
    summary = {}
    for stage in ("before", "group", "solo", "reconnect"):
        for r in rows:
            d = {"initial": r["before"]} if stage == "before" else r[stage]
            r[stage + "_scores"] = {
                a: panel(stage, r["block"], k) for a, k in d.items()
            }
        v = {
            a: [r[stage + "_scores"][a] for r in rows]
            for a in rows[0][stage + "_scores"]
        }
        summary[stage] = {
            a: dict(mean=mean(x), live_minus=contrast(v.get("live", x), x))
            for a, x in v.items()
        }
    return dict(summary=summary, rows=rows)


if __name__ == "__main__":
    main(run)
