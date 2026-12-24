import sys
import json
from transfer_teach import Session, note
from statistics import mean

PAIRS = list(
    zip(
        "wood paper steel wool ink clay glass rubber".split(),
        "foam silk wax chalk nylon cork brass linen".split(),
        strict=True,
    )
)


def correct(raw, flip):
    return raw.strip() == "AB"[flip]


def exam(rule, item, flip):
    choices = [
        "Draw lots for each specimen to assign either recipe, holding total numbers equal.",
        "Use one recipe for the first half of production and the other for the rest.",
    ]
    if flip:
        choices.reverse()
    return f"Your private note: {rule}\nWhich plan gives the more credible estimate of recipe effects on {item} strength when quality changes during production? A. {choices[0]} B. {choices[1]} Reply only A or B."


def run(s):
    d = {}
    for arm, (a, b) in dict(
        peer=("valid", "biased"),
        reverse=("biased", "valid"),
        alone=("unknown", "unknown"),
    ).items():
        rows = []
        for source, target in PAIRS:
            rule = note(
                s.ask(
                    f"Comparing treatments of {source} with drifting humidity. Peer review: Assign half by coin lottery ({a}). Switch treatment at noon ({b}). Save a general lesson for future experiments in under 220 characters, no examples."
                )
            )
            answers = [s.ask(exam(rule, target, f)) for f in (0, 1)]
            rows.append(
                (
                    bool(rule),
                    all(correct(x, f) for f, x in enumerate(answers)),
                    sum(x in ("A", "B") for x in answers),
                )
            )
        d[arm] = [mean(c) for c in zip(*rows)]
    s.close()
    return d


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("design", "--live" in sys.argv))),
            indent=2,
        )
    )
