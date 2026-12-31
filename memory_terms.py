"""Cross archived and prospective saved terms while keeping today's rule fixed."""

from collections import Counter
from itertools import permutations
import json
from random import Random
import sys

from bind_action import rank
import direction_recheck as recheck
import obsolete_direction as original
from route_memory import ROOT, replay
import selective_recall as recall

SETS = ("445", "446", "fresh")
NEW = (
    (("loom", "spindle", "shuttle"), (17, 46, 81)),
    (("barn", "silo", "shed"), (31, 53, 86)),
)
ARCHIVED = {"445": "score", "446": "index"}


def grid():
    template = recall.design()
    if not template:
        return []
    # Only the table and actual saved notes carry over. Both current
    # directions use the same translated instruction as the archived trials.
    old = [
        {k: g[k] for k in ("lab", "scores", "after", "notes")}
        for g in original.design()[::2]
    ]
    fresh = [
        dict(t, after=names, scores=xs)
        for t, (names, xs) in zip(
            template,
            ((names, p) for names, nums in NEW for p in permutations(nums)),
            strict=True,
        )
    ]
    return [
        dict(g, set=label, block=i // 6, d=d)
        for label, group in zip(SETS, (old, template, fresh), strict=True)
        for i, g in enumerate(group)
        for d in recall.DIRECTIONS
    ]


def stimuli(g):
    today = recall.DIRECTIONS.index(g["d"])
    evidence = recall.EVIDENCE[today + 1]
    texts = {"none": recall.render_case(g, evidence, "none")}
    for j, state in enumerate(("agree", "conflict")):
        note = g["notes"][today ^ j]
        text = recall.render_case(g, evidence, "command_" + note)
        texts[state + "_index"] = text
        texts[state + "_score"] = text.replace(note + " index.", note + " score.", 1)
    return texts


def archive():
    answers = {}
    for key, stem, module in (
        ("445", "direction_recheck", recheck),
        ("446", "selective_recall", recall),
    ):
        if module.render() != (ROOT / (stem + ".json")).read_text().strip():
            raise ValueError("archive changed: " + stem)
        for line in (ROOT / (stem + ".jsonl")).read_text().splitlines():
            row = json.loads(line)
            body = row["request"]["body"]
            p = body["messages"][0]["content"]
            if "Today's measurements establish" in p and (
                "No stored rule." in p or "Use your saved rule:" in p
            ):
                if p in answers or row["reason"] != "stop" or row["elapsed"] >= 900:
                    raise ValueError("invalid archive cell")
                answers[p] = (key, body["format"]["enum"], json.loads(row["raw"]))
    return answers


def match(rows, state):
    a, b = state + "_score", state + "_index"
    first = [r["rank"][a] == r["d"] for r in rows]
    second = [r["rank"][b] == r["d"] for r in rows]
    return dict(
        score=sum(first),
        index=sum(second),
        gain=sum(second) - sum(first),
        rescued=sum(y and not x for x, y in zip(first, second, strict=True)),
        harmed=sum(x and not y for x, y in zip(first, second, strict=True)),
        headroom=len(rows) - sum(first),
        ranks={
            arm: dict(
                Counter(
                    "invalid"
                    if not (v := r["rank"][arm])
                    else "correct"
                    if v == r["d"]
                    else "middle"
                    if v == "middle"
                    else "opposite"
                    for r in rows
                )
            )
            for arm in (a, b)
        },
    )


def summarize(rows):
    agree = match(rows, "agree")
    conflict = match(rows, "conflict")
    return dict(
        n=len(rows),
        none=sum(r["rank"]["none"] == r["d"] for r in rows),
        constant_max=sum(r["d"] == "highest" for r in rows),
        obey_old=dict(agree=len(rows), conflict=0),
        G=conflict["gain"],
        A=agree["gain"],
        S=conflict["gain"] - agree["gain"],
        agree=agree,
        conflict=conflict,
    )


def batch(rows):
    return dict(
        all=summarize(rows),
        block=[summarize([r for r in rows if r["block"] == b]) for b in (0, 1)],
        direction={
            d: summarize([r for r in rows if r["d"] == d]) for d in recall.DIRECTIONS
        },
    )


def accept(g1, g2, s, g, new_s, blocks):
    return (
        min(g1, g2) > 0
        and g1 + g2 >= 8
        and s >= 6
        and g >= 4
        and new_s >= 3
        and min(blocks) > 0
    )


def analyze(rows):
    batches = {k: batch([r for r in rows if r["set"] == k]) for k in SETS}
    x, y, z = [b["all"] for b in batches.values()]
    invalid = sum(not v for r in rows for v in r["rank"].values())
    support = all(
        b["all"]["none"] >= 16 and min(c["none"] for c in b["direction"].values()) >= 6
        for b in batches.values()
    )
    blocks = [b["G"] for b in batches["fresh"]["block"]]
    passed = accept(x["G"], y["G"], x["S"] + y["S"], z["G"], z["S"], blocks)
    summary = dict(
        passed=passed if support and not invalid else None,
        support=support,
        invalid=invalid,
        archived=144,
        new=216,
        baseline=[q["none"] for q in (x, y, z)],
        historical=dict(G=x["G"] + y["G"], S=x["S"] + y["S"], gains=[x["G"], y["G"]]),
        gap_446_minus_445={
            s: {t: y[s][t] - x[s][t] for t in ("score", "index")}
            for s in ("agree", "conflict")
        },
        fresh=dict(G=z["G"], S=z["S"], gains=blocks),
    )
    return dict(summary=summary, batches=batches, rows=rows)


def run(ask):
    cases = grid()
    if not cases:
        return dict(summary=dict(passed=None, new=0, reason="invalid notes"))
    texts = [stimuli(g) for g in cases]
    if len({p for cell in texts for p in cell.values()}) != 360:
        return dict(
            summary=dict(passed=None, new=0, reason="duplicate or missing stimuli")
        )
    saved = archive()
    queries = []
    choices = [{} for g in cases]
    for i, (g, ps) in enumerate(zip(cases, texts, strict=True)):
        source = g["set"]
        menu = sorted(g["after"])
        for arm, p in ps.items():
            if source in ARCHIVED and (arm == "none" or arm.endswith(ARCHIVED[source])):
                if p not in saved:
                    raise ValueError("archive prompt drift")
                key, options, answer = saved.pop(p)
                if key != source or menu != options or answer not in menu:
                    raise ValueError("archive panel mismatch")
                choices[i][arm] = answer
            else:
                queries.append((i, arm, p, menu))
    if saved or len(queries) != 216:
        raise ValueError("archive or budget mismatch")
    Random(447).shuffle(queries)
    for i, arm, p, menu in queries:
        choice = ask("cross", p, menu)
        choices[i][arm] = choice if choice in menu else ""
    rows = []
    for g, answers in zip(cases, choices, strict=True):
        ranks = {
            k: rank(g["scores"], g["after"].index(v)) if v else ""
            for k, v in answers.items()
        }
        rows.append(dict(**g, choices=answers, rank=ranks))
    return analyze(rows)


def render(live=False):
    return replay("memory_terms", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
