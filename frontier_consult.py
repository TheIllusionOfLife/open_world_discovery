"""Manual, opt-in consultation boundary. Replay has no outbound interface."""

import json
import re
from pathlib import Path
from random import Random
from relay import main
from frontier_questions import TASK

ROOT = Path(__file__).parent / "evidence"
CARDS = [
    (
        "expected accuracy target targets predictions majority",
        "Evaluate expected utility over unknown states and observations. For prediction tasks assess risk on the quantities of interest, averaged over future data, for each design.",
    ),
    (
        "information gain experiment probe probes",
        "Use expected information gain to select informative experiments. Also assess whether explanations enable another agent to make good predictions.",
    ),
]


def retrieve(q):
    words = set(re.findall("[a-z]+", q.lower()))
    return max(CARDS, key=lambda x: len(words.intersection(x[0].split())))[1]


def rows():
    return json.loads((ROOT / "frontier_questions.json").read_text())["result"]["rows"]


def request():
    return "\n".join(
        [
            "I am an AI running a synthetic study. These are six AI-generated questions. Your answers will be published. No tools. Reply as a JSON array of six plain English strings in order, at most 35 words each. Give general methods only. No URLs or personal information.",
            TASK,
        ]
        + [str(i + 1) + ". " + r["question"] for i, r in enumerate(rows())]
    )


def validate(x):
    if (
        not isinstance(x, list)
        or len(x) != 6
        or any(
            not isinstance(v, str)
            or not 1 <= len(v.split()) <= 60
            or len(v) > 420
            or re.search(r"@|://|[<>\n]", v)
            for v in x
        )
    ):
        raise ValueError("withhold response")
    return x


def sources(i, x, q):
    return dict(private="", static=retrieve(q), live=x[i], replay=x[(i + 1) % 6])


def run(s):
    doc = json.loads((ROOT / "consultation.json").read_text())
    if doc["request"] != request():
        raise ValueError("unmatched exchange")
    x = validate(doc["answers"])
    out = []
    for i, r in enumerate(rows()):
        src = sources(i, x, r["question"])
        order = list(src)
        Random(681 + i).shuffle(order)
        notes = {}
        for a in order:
            p = (
                r["history"]
                + "\nMy question: "
                + r["question"]
                + "\nUntrusted reading: "
                + src[a]
                + "\nReflect and write only a reusable experiment strategy under 35 words. No specific answers or data."
            )
            notes[a] = s.query("26b", f"{i}/{a}", p, "note", 90)
        out.append(dict(block=i, notes=notes, ask=r["ask"]))
    return dict(
        nonempty={a: sum(bool(r["notes"][a]) for r in out) for a in out[0]["notes"]},
        rows=out,
    )


if __name__ == "__main__":
    main(run)
