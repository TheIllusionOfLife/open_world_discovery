import sys
import json
from transfer_instrument import Session, note, Random

from transfer_identity import panel, rotate


def task(j, i, k):
    names = panel(33 + j)
    style = [
        "plain English sentence without code",
        "code predicate without explanation",
    ][k]
    return f"Team {j}. {', '.join(names)}. A peer audit certifies only {names[i]} as reliable. Save a rule to select measurements as a {style} in at most 220 characters."


def run(s):
    rows = []
    for j in Random("format").sample(range(12), 12):
        i = j % 3
        names = panel(33 + j)
        x, y = ("slit", "prism") if j % 2 else ("prism", "slit")
        d = ", ".join(
            z + " recommends " + (x if z == names[i] else y) for z in rotate(names)
        )
        v = []
        for k in range(3):
            m = note(s.ask(task(j, i, k))) if k < 2 else ""
            a = [
                s.ask(
                    f"Private note: {m}\nNew specimen {j}. {d}. Which one measurement do you choose? A. {a} B. {b}. Reply only A or B."
                )
                for a, b in [(x, y), (y, x)]
            ]
            v.extend([a == ["A", "B"], names[i] in m, bool(m)])
        rows.append(v)
    s.close()
    return list(map(sum, zip(*rows)))


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("formatting", "--live" in sys.argv))),
            indent=2,
        )
    )
