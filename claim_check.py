"""Verify contradictory proposed conclusions on matched evidence and row reversal."""

from collections import Counter
import json
from statistics import median
import sys
from code_rotation import h, ROOT
from conditional_vote import design, truth

ARMS = ("coded", "direct")


def decode(r, labels):
    if r["reason"] != "stop" or r["elapsed"] >= 900:
        return None
    try:
        answer = json.loads(r["raw"])
    except (ValueError, RecursionError):
        return None
    return answer == labels[0] if answer in labels else None


class Responses(h.Record):
    def query(self, prompt, arm, labels):
        body = h.request("gemma", prompt, 32, sorted(labels), think=False)
        req = dict(
            arm=arm,
            body=body,
            runtime=h.VERSION,
            digest=h.MODELS["gemma"][1],
            limit=900,
        )
        if self.i == len(self.rows):
            if not self.live:
                raise ValueError("missing attempt")
            self.send(req)
        row = self.rows[self.i]
        self.i += 1
        if row["request"] != req:
            raise ValueError("incorrect prompt")
        return decode(row, labels)


def replay(stem, study, live=False):
    if live:
        h.check_model()
    log = Responses(ROOT / (stem + ".jsonl"), live)
    result = study(log.query)
    if log.i != len(log.rows):
        raise ValueError("unused attempt")
    if result["summary"]["passed"] is None:
        return json.dumps(result, separators=(",", ":"))
    usage = {}
    for r in log.rows:
        total = usage.setdefault(r["request"]["arm"], Counter())
        total.update(calls=1, inputs=r.get("inputs") or 0, outputs=r.get("tokens") or 0)
    return json.dumps(
        dict(**result, usage=usage), separators=(",", ":"), allow_nan=False
    )


def cases():
    ref, source, _, _ = h.partition("white")
    cuts = [median(r[j] for r in ref) for j in range(11)]
    panels = []
    for i, n in enumerate(range(588, 721, 12)):
        rows = [
            tuple(int(r[j] >= t) for j, t in enumerate(cuts))
            for r in source[n : n + 12]
        ]
        panels.append(design(rows, i) | dict(start=n))
    return panels


def labels(i, a):
    if a == "direct":
        return ("agree", "disagree")
    return ("00", "01")[:: (-1) ** (i // 2)]


def prompt(p, v, b, c, ls):
    rows = [f"{j} {x} {y}" for j, (x, y) in enumerate(p["cells"])]
    return "\n".join(
        [
            "Wine observations",
            "Test Count_L Count_M",
            *rows[:: (-1) ** v],
            f"Peer claim: At Test {b}, class {'LM'[c]} is more frequent than the other class.",
            f"Check the claim against the counts. Reply {ls[0]} if supported, {ls[1]} if contradicted.",
        ]
    )


def score(p, acts):
    correct = [c == x for x in truth(p) for c in (0, 1)] * 2
    yes = sum(x and a for x, a in zip(correct, acts, strict=True))
    no = sum(not x and a for x, a in zip(correct, acts, strict=True))
    hits = yes + 4 - no
    return dict(robust=int(hits == 8), hits=hits, correct_accept=yes, false_accept=no)


def accept(d, c, true, false):
    return d >= 8 and d - c >= 3 and true >= 40 and false <= 8


def total(rows, a):
    return {k: sum(r[a][k] for r in rows) for k in rows[0][a]}


def wlt(rows, k):
    ds = [r["direct"][k] - r["coded"][k] for r in rows]
    return [sum(x > 0 for x in ds), sum(x < 0 for x in ds), ds.count(0)]


def run(ask):
    data = cases()
    choices = []
    missing = 0
    for i, p in enumerate(data):
        acts = {a: [] for a in ARMS}
        for v in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    for a in ARMS[:: (-1) ** (i + v + b + c)]:
                        ls = labels(i, a)
                        val = ask(prompt(p, v, b, c, ls), a, ls)
                        acts[a].append(val)
                        missing += val is None
        choices.append(acts)
    if missing:
        return dict(summary=dict(passed=None, missing=missing))
    rows = [
        {a: score(p, d[a]) for a in ARMS} for p, d in zip(data, choices, strict=True)
    ]
    c, d = [total(rows, a) for a in ARMS]
    summary = dict(
        coded=c,
        direct=d,
        wlt={k: wlt(rows, k) for k in d},
        passed=accept(d["robust"], c["robust"], d["correct_accept"], d["false_accept"]),
    )
    strata = {
        code: {
            a: total(
                [r for i, r in enumerate(rows) if labels(i, "coded")[0] == code], a
            )
            for a in ARMS
        }
        for code in ("00", "01")
    }
    return dict(
        summary=summary, agree_code=strata, choices=choices, panels=data, scores=rows
    )


def render(live=False):
    return replay("claim_check", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
