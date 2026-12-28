"""Peer routing demonstrations, then recipient-written memory only."""

from collections import Counter
from itertools import permutations
import json
from random import Random
import re
import sys
from claim_check import h, total, ROOT

VOCAB = (
    (("amber", "teal", "ruby"), ("lake", "hill", "park")),
    (("birch", "maple", "pine"), ("west", "east", "base")),
)
ARMS = ("solo", "peer", "wrong")


def histories():
    groups = []
    for cues, names in VOCAB:
        for assignment in permutations(names):
            i = len(groups)
            rng = Random("route-memory/" + str(i))
            highs = iter(rng.sample(range(51, 90), 18))
            train, test = [], []
            for j, (cue, key) in enumerate(zip(cues, assignment, strict=True)):
                for seen in (True, False):
                    win = (i + j) % 2 if seen else rng.randrange(2)
                    distract = 1 - win if seen else (i + i // 2 + j) % 2
                    rows = []
                    for name in names:
                        x = next(highs)
                        sign = win if name == key else distract
                        rows.append((name, *((x, 100 - x)[:: (-1) ** sign])))
                    rng.shuffle(rows)
                    ex = dict(cue=cue, rows=rows, target=key + "_" + "LR"[win])
                    if seen:
                        train.append(ex)
                    else:
                        other = [
                            (n, y, x) if n == key else (n, x, y) for n, x, y in rows
                        ]
                        test.append(
                            [
                                ex,
                                dict(cue=cue, rows=other, target=key + "_" + "RL"[win]),
                            ]
                        )
            groups.append(
                dict(cues=cues, names=names, routes=assignment, train=train, test=test)
            )
    return groups


def display(x):
    return "\n".join(
        ["cue=" + x["cue"], "record L R", *(f"{n} {v} {w}" for n, v, w in x["rows"])]
    )


def practice(g, a):
    lines = [
        "Each cue always refers to one record. No two cues share a record. The sensor with the larger count on that record wins. Solved batches:"
    ]
    for x, k in zip(g["train"], g["routes"], strict=True):
        lines.extend([display(x), "winner=" + x["target"][-1]])
        if a != "solo":
            ns = g["names"]
            lines.append(
                "Supporting record from peer: "
                + ns[(ns.index(k) + int(a == "wrong")) % 3]
            )
    lines.append(
        "Write a private note for new batches. Give only the three cue->record mappings, one per line. Use the exact names and ASCII ->. No numbers, examples or explanation. Limit 240 characters."
    )
    return "\n".join(lines)


def query(x, note):
    return (
        "Use your own memory of which record a cue refers to. Select that record and its higher-count sensor. Return record_sensor.\nYour note:\n"
        + note
        + "\nNew batch:\n"
        + display(x)
    )


def clean(s):
    return "" if any(c.isdigit() for c in s) else s.strip()[:240]


def parse(note, g):
    # Read the entire right hand side, including competing names in lists.
    entries = []
    for line in note.lower().splitlines():
        keys = list(re.finditer(r"\b([a-z]+)\s*->", line))
        for i, key in enumerate(keys):
            end = keys[i + 1].start() if i + 1 < len(keys) else len(line)
            entries.append(
                (key[1], line[key.end() : end].strip().rstrip(",;.").strip())
            )

    def read(cue):
        vals = {r for k, r in entries if k == cue}
        return next(iter(vals)) if len(vals) == 1 and vals <= set(g["names"]) else None

    return list(map(read, g["cues"]))


def score(g, answers):
    expected = [x["target"] for pair in g["test"] for x in pair]
    pairs = list(zip(answers, expected, strict=True))
    correct = [a == x for a, x in pairs]
    return dict(
        hits=sum(correct),
        pairs=sum(correct[j] and correct[j + 1] for j in (0, 2, 4)),
        address=sum(a[:-2] == x[:-2] for a, x in pairs),
        switch=sum(
            bool(a and b and a[-1] != b[-1])
            for a, b in zip(answers[::2], answers[1::2], strict=True)
        ),
    )


def majority(g):
    return score(
        g,
        [
            x["target"][:-1]
            + ("L" if sum(v > w for n, v, w in x["rows"]) >= 2 else "R")
            for t in g["test"]
            for x in t
        ],
    )


def accept(peer, solo, wrong, gains):
    return peer >= 24 and peer - solo >= 6 and peer - wrong >= 9 and min(gains) > 0


def schedule(data):
    for i, g in enumerate(data):
        j = i % 3
        for a in ARMS[j:] + ARMS[:j]:
            yield i, g, a


def run(ask):
    data = histories()
    notes = [{} for _ in data]
    decisions = [{} for _ in data]
    rows = [{} for _ in data]
    invalid = missing = 0
    for i, g, a in schedule(data):
        raw = ask(a, practice(g, a), None)
        note = clean(raw)
        invalid += not note
        notes[i][a] = dict(
            text=note, route=parse(note, g), length=len(note), raw_length=len(raw)
        )
    for i, g, a in schedule(data):
        menu = sorted(n + "_" + s for n in g["names"] for s in "LR")
        answers = []
        for pair in g["test"]:
            for x in pair:
                v = ask(a, query(x, notes[i][a]["text"]), menu)
                missing += v not in menu
                answers.append(v if v in menu else "")
        decisions[i][a] = answers
        mapped = sum(
            x == y for x, y in zip(notes[i][a]["route"], g["routes"], strict=True)
        )
        rows[i][a] = score(g, answers) | dict(mapped=mapped)
    totals = {a: total(rows, a) for a in ARMS}
    subgroups = [
        {a: total(part, a)["pairs"] for a in ARMS} for part in (rows[:6], rows[6:])
    ]
    gains = [r["peer"] - r["solo"] for r in subgroups]
    changes = {}
    for a in ("solo", "wrong"):
        ds = [r["peer"]["pairs"] - r[a]["pairs"] for r in rows]
        changes[a] = [sum(x > 0 for x in ds), sum(x < 0 for x in ds), ds.count(0)]
    passed = (
        accept(*(totals[a]["pairs"] for a in ("peer", "solo", "wrong")), gains)
        if invalid <= 1 and missing <= 10
        else None
    )
    return dict(
        summary=dict(
            passed=passed,
            invalid_notes=invalid,
            invalid_calls=missing,
            **totals,
            by_block=subgroups,
            wlt=changes,
        ),
        notes=notes,
        actions=decisions,
        scores=rows,
        shortcut=[majority(g) for g in data],
        histories=data,
    )


class Session(h.Record):
    def ask(self, arm, prompt, menu):
        body = h.request(
            "gemma", prompt, 128 if menu is None else 32, menu, think=False
        )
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
        r = self.rows[self.i]
        self.i += 1
        if r["request"] != req:
            raise ValueError("request drift")
        if r["reason"] != "stop" or r["elapsed"] >= 900:
            return ""
        if menu is None:
            return r["raw"]
        try:
            answer = json.loads(r["raw"])
        except (ValueError, RecursionError):
            return ""
        return answer if answer in menu else ""


def replay(stem, study, live=False):
    if live:
        h.check_model()
    log = Session(ROOT / (stem + ".jsonl"), live)
    result = study(log.ask)
    if log.i != len(log.rows):
        raise ValueError("unused responses")
    usage = {}
    for r in log.rows:
        total = usage.setdefault(r["request"]["arm"], Counter())
        total.update(calls=1, inputs=r.get("inputs") or 0, outputs=r.get("tokens") or 0)
    return json.dumps(
        dict(**result, usage=usage), separators=(",", ":"), allow_nan=False
    )


def render(live=False):
    return replay("route_memory", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
