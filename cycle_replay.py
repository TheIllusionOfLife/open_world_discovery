from statistics import mean
import json
from pathlib import Path
from relay import main
from cycle_practice import groups, advice, freeze, summary


def read(name):
    path = Path(__file__).parent / "evidence" / f"cycle_{name}.json"
    return json.loads(path.read_text())["result"]["cases"]


def contrast(cases, reference):
    expected = [(g["i"], b) for g in groups() for b in range(2)]
    for records in (cases, reference):
        if [(c["block"], c["seen"]) for c in records] != expected:
            raise ValueError("incomplete or unmatched histories")
    delta = [
        a["accuracy"] - b["accuracy"] for a, b in zip(cases, reference, strict=True)
    ]
    diffs = [mean(delta[i : i + 2]) for i in range(0, len(delta), 2)]
    return dict(
        mean=mean(diffs),
        by_block=diffs,
        wins=sum(d > 0 for d in diffs),
        losses=sum(d < 0 for d in diffs),
    )


def evaluate(cases, *refs):
    return dict(
        differences={name: contrast(cases, read(name)) for name in refs},
        long_notes=sum(len(c["note"].split()) > 30 for c in cases),
        empty=sum(not c["note"] for c in cases),
    ) | summary(cases)


def run(s):
    cases = []
    for g in groups():
        for b in (0, 1):
            note = advice(s, f"{g['i']}/{1 - b}/teacher", g["archive"], 1 - b)
            cases.append(freeze(s, g, b, note))
    return evaluate(cases, "practice")


if __name__ == "__main__":
    main(run)
