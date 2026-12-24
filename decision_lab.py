"""Matched local Muse calls. The replay path never contacts a model."""

import json
from dataclasses import dataclass
from pathlib import Path
from random import Random
from collections import Counter
from muse_session import api, request, MODELS, VERSION
import time


def valid(x, n):
    return len(x) == n and set(x) <= set("01")


def codes(n):
    return [format(i, f"0{n}b") for i in range(2**n)] if n else None


class Lab:
    def __init__(self, key, live, closed=False):
        self.closed = closed
        self.path = Path(f"evidence/lab_{key}.jsonl")
        self.live = live
        self.rows = self.path.read_text().splitlines() if self.path.exists() else []
        self.i = 0
        self.c = Counter(
            dict(calls=0, tokens=0, length=0, timeouts=0, invalid=0, overlong=0)
        )
        if live:
            tag, digest, _ = MODELS["muse"]
            assert api(11629, "version")["version"] == VERSION
            assert any(
                x["name"] == tag and x["digest"] == digest and not x.get("remote_host")
                for x in api(11629, "tags")["models"]
            )

    def ask(self, p, n=1):
        body = request("muse", p, 4096, codes(n) if self.closed else None)
        body["options"]["num_ctx"] = 8192
        req = dict(
            i=self.i, digest=MODELS["muse"][1], runtime=VERSION, limit=900, body=body
        )
        if self.i < len(self.rows):
            r = json.loads(self.rows[self.i])
            if r["request"] != req:
                raise ValueError(f"changed prompt {self.i}")
        else:
            if not self.live:
                raise ValueError(f"no result at {self.i}")
            start = time.monotonic()
            try:
                z = api(11629, "chat", body, 900)
                r = dict(
                    raw=z["message"]["content"],
                    reason=z["done_reason"],
                    tokens=z.get("eval_count", 0),
                    input_tokens=z.get("prompt_eval_count", 0),
                )
            except TimeoutError:
                r = dict(raw="", reason="timeout", tokens=0)
            except RuntimeError as error:
                if str(error) != "local inference failed: 500":
                    raise
                r = dict(raw="", reason="http_500", tokens=None)
            r.update(request=req, elapsed=time.monotonic() - start)
            with self.path.open("a") as f:
                print(json.dumps(r), file=f)
        self.last = r
        self.fresh = self.i >= len(self.rows)
        self.i += 1
        self.c["calls"] += 1
        self.c["tokens"] += r["tokens"] or 0
        self.c["length"] += r["reason"] == "length"
        self.c["timeouts"] += r["reason"] == "timeout" or r["elapsed"] > 900
        s = r["raw"].strip()
        if self.closed and n and s.startswith('"') and s.endswith('"'):
            s = s[1:-1]
        if n == 0:
            self.c["overlong"] += len(s) > 240
        if (
            r["reason"] != "stop"
            or r["elapsed"] > 900
            or not s
            or (not valid(s, n) if n else len(s) > 240)
        ):
            self.c["invalid"] += 1
            return ""
        return s

    def finish(self):
        if self.i < len(self.rows):
            raise ValueError("extra rows")
        return dict(self.c)


@dataclass
class Board:
    wires: list
    polar: list
    probes: list
    key: int
    hidden: int
    target: str
    answer: int

    def outputs(self, x):
        return "".join(str(int(x[j]) ^ p) for j, p in zip(self.wires, self.polar))

    def laws(self):
        return " ".join(
            f"Rule {j} predicts bit {w + 1} from left"
            + (" inverted." if p else " unchanged.")
            for j, (w, p) in enumerate(zip(self.wires, self.polar))
        )


def board(seed, i):
    r = Random(f"{seed}/{i}")
    k, h, y = i % 2, i // 2 % 2, (i // 4 + i) % 2
    b = Board(
        r.sample(range(4), 2), [r.randrange(2) for _ in range(2)], [], k, h, "", y
    )
    inputs = [format(j, "04b") for j in range(16)]
    r.shuffle(inputs)

    def find(disagree, answer=None):
        return next(
            x
            for x in inputs
            if x not in b.probes
            and (len(set(b.outputs(x))) == 2) == disagree
            and (answer is None or int(b.outputs(x)[h]) == answer)
        )

    b.probes = [find(k == j) for j in range(2)]
    b.target = find(True, y)
    return b


RULE = "Calculate each rule's output at both inputs. Choose where they differ, match the observation to a rule, then apply that rule to the new input."


def learn(s, i):
    b = board("practice", i)
    return s.ask(
        f"Training with peer: {b.laws()} Inputs {b.probes}. The peer identified input {b.probes[b.key]} as informative. Write a general strategy for one measurement and a later prediction. No examples, IDs or digits, max 25 words. Only the strategy.",
        0,
    )


def decide(s, b, m, mode):
    q = f"Private strategy: {m}\nOne rule is true. {b.laws()} X={b.probes[0]}, Y={b.probes[1]}."
    prep = s.ask(
        q
        + (
            " Predict X,Y under rule 0 then X,Y under rule 1. Output only four bits in that order."
            if mode == 0
            else " Copy X then Y as eight bits. Output only these eight bits."
        ),
        4 if mode == 0 else 8,
    )
    label = (
        "Predictions for X,Y under rule 0 then X,Y under rule 1"
        if mode == 0
        else "Input copy"
    )
    choices = [
        s.ask(
            f"{q} {label}: {prep}. Which measurement identifies the rule? 0={b.probes[j]}, 1={b.probes[1 - j]}. Output one bit, the choice index only."
        )
        for j in (0, 1)
    ]
    obs = "No measurement."
    if choices[0]:
        x = b.probes[int(choices[0])]
        obs = f"At {x} observed {b.outputs(x)[b.hidden]}."
    final = s.ask(
        f"Private strategy: {m}\nOne rule is true. {b.laws()} {obs} Predict at {b.target}. Output only one bit."
    )
    gold = (
        "".join(map("".join, zip(*(b.outputs(x) for x in b.probes))))
        if mode == 0
        else "".join(b.probes)
    )
    return [
        int(choices == [str(b.key), str(1 - b.key)]),
        int(final == str(b.answer)),
        int(prep == gold),
        int(choices[0] == str(b.key)),
    ]


def recovery(live):
    s = Lab("forecast", live)
    dev = [
        all(all(row) for row in [decide(s, board("dev", i), RULE, k) for k in range(2)])
        for i in range(10)
    ]
    out = dict(dev=sum(dev), invalid_dev=s.c["invalid"])
    if sum(dev) >= 9:
        rows = [[], []]
        for i in range(12):
            m = learn(s, i)
            for k in range(2):
                rows[k].append(decide(s, board("fresh", i), m, k))
        out["paired"] = [list(map(sum, zip(*v))) for v in rows]
        out["invalid_test"] = s.c["invalid"] - out["invalid_dev"]
    return dict(**out, quality=s.finish())
