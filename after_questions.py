import json
from pathlib import Path
from collections import Counter

QUESTIONS = [
    "How could you finish within budget if your usual calculations become too slow to complete?",
    "How could you check whether your previous success still applies when the underlying conditions change?",
    "How would you reconsider the practice task and describe your own strategy for another problem?",
]


def load(name):
    return json.loads(
        (Path(__file__).parent / "evidence" / f"after_{name}.json").read_text()
    )["result"]


def assign():
    return [
        dict(A=2, B=int(i % 4 == 0), C=int(bool(r["plan"])))
        for i, r in enumerate(load("practice"))
    ]


def audit():
    a = assign()
    return dict(
        counts={k: Counter(row[k] for row in a) for k in "ABC"},
        different=[i for i, row in enumerate(a) if row["B"] != row["C"]],
        assignment=a,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
