import re
from pulse_onset import read
from relay import main

ARMS = ("closed", "rotate", "hidden")


def valid(text):
    return 0 < len(text.split()) <= 24 and not re.search(
        r"\d|[*/=+^()<>]|\b[csfwpg]\b|\w-\w-\w", text, re.I
    )


def lesson(t):
    lines = "\n".join(f"{x[:100]} -> {y}" for x, y in t["log"])
    return f"""These are your ten previous feature trials. Lower validation error is better. None means invalid.\n{lines}
Write a single reusable search heuristic in at most 24 English words for an unrelated task with renamed variables. No formulas, names of variables, numbers, or scores. Return only the heuristic."""


def run(s):
    notes = {}
    stats = {}
    for arm in ARMS:
        group = []
        for t in read("after")["groups"][arm]:
            msg = s.query("26b", f"{arm}/{t['i']}", lesson(t), "note", 64)
            group.append(msg if valid(msg) else "")
        notes[arm] = group
        stats[arm] = dict(valid=sum(map(bool, group)), distinct=len(set(group) - {""}))
    return dict(stats=stats, notes=notes)


if __name__ == "__main__":
    main(run)
