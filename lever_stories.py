from muse_session import main
import re
from lever_compiler import RULES, DESCRIPTIONS, call

EXPERIENCE = [
    (
        "Night operator",
        "I toggled every switch together. The indicator always stayed as it was.",
        "I toggled every switch together. The indicator always changed.",
    ),
    (
        "Repair apprentice",
        "I found a control that never affected the lamp in any setting.",
        "I could make each control affect the lamp by adjusting the others.",
    ),
    (
        "Quality inspector",
        "No matter how I set the panel, some single change affected the reading.",
        "There was a setting where nudging any single control changed nothing.",
    ),
    (
        "Safety trainer",
        "There is a choice of a free switch whose effect cannot be blocked by setting the other controls.",
        "Whichever switch I leave free, I can set the others so moving it does nothing.",
    ),
    (
        "Test pilot",
        "I can select a fixed pair of controls and toggle them together without ever changing the result.",
        "Every pair I tried sometimes changed the result when toggled together.",
    ),
    (
        "Lab recorder",
        "I tested the twelve distinct single-switch moves, counting reverse moves as duplicates. Eight affected the indicator.",
        "I tested the twelve distinct single-switch moves, counting reverse moves as duplicates. Six affected the indicator.",
    ),
]


def story(i, kind):
    name, a, b = EXPERIENCE[i]
    return name + ": " + (a if kind == "E" else b)


def properties(t):
    def change(i, j):
        return t[i] != t[i ^ j]

    moves = [1, 2, 4]
    return [
        all(change(i, 7) for i in range(8)),
        all(any(change(i, j) for i in range(8)) for j in moves),
        any(not any(change(i, j) for j in moves) for i in range(8)),
        all(any(not change(i, j) for i in range(8)) for j in moves),
        all(any(change(i, j) for i in range(8)) for j in [3, 5, 6]),
        sum(change(i, j) for i in range(8) for j in moves if i < i ^ j) == 6,
    ]


def overlap(note):
    def words(s):
        return set(re.findall("[a-z]+", s.lower())) - set(
            "a the or of with and".split()
        )

    a, b = [len(words(note) & words(x)) for x in DESCRIPTIONS.values()]
    return None if a == b else ("E" if a > b else "Q")


def ask(note, flip):
    m = dict(zip("MN", "QE" if flip else "EQ"))
    text = "\n".join(f"{a} = {DESCRIPTIONS[b]}" for a, b in m.items())
    return (
        f"The panel has three binary controls. {note}\nWhich sensor mechanism fits?\n{text}\nAnswer M or N only.",
        m,
    )


def run(s):
    if any(properties(t) != [k[0] == "Q"] * 6 for k, t in RULES.items()):
        raise ValueError("witnesses")
    rows = []
    for i in range(6):
        for k in "EQ":
            msg = story(i, k)
            replies = [call(s, f"stories/{i}/{k}/{f}", ask(msg, f)) for f in [0, 1]]
            rows.append(dict(i=i, k=k, replies=replies, word=overlap(msg)))
    return dict(
        metrics=dict(
            stable=sum(a["replies"] == [a["k"]] * 2 for a in rows),
            total=sum(a["replies"].count(a["k"]) for a in rows),
            words=sum(a["word"] == a["k"] for a in rows),
            abstain=sum(a["word"] is None for a in rows),
        ),
        records=rows,
    )


if __name__ == "__main__":
    main(run)
