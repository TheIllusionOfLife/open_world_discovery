import sys
import json
from transfer_instrument import Session, note, Random


def lesson(i, m, k):
    x = "XYZ"[i % 3]
    y = "XYZ"[(i + 1) % 3]
    a, b = ("?", "?") if k == 1 else ((y, x) if bool(m) != (k == 2) else (x, y))
    return f"Region {i}. Three labs recommend sensors. Peer followup revealed accurate sensor. {x}{y}{x} -> {a}, {y}{y}{x} -> {b}. Same reporting mechanism on new tasks. Save a general rule to choose one sensor in 220 characters, no examples or names."


def run(s):
    out = []
    for k in range(3):
        v = [0, 0]
        for i in Random("consensus").sample(range(12), 12):
            m = i % 2
            rule = note(s.ask(lesson(i, m, k)))
            a, b = ("oak", "elm") if (i // 2) % 2 else ("elm", "oak")
            votes = [a] * 3
            votes[i % 3] = b
            picks = [
                s.ask(
                    f"Your note: {rule}\nNew problem, same region. Three lab recommendations: {', '.join(votes)}. Choose the accurate sensor. A. {x} B. {y} Reply only A or B."
                )
                for x, y in [(a, b), (b, a)]
            ]
            v[m] += picks == list("BA" if m else "AB")
        out.append(v)
    s.close()
    return out


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("consensus", "--live" in sys.argv))),
            indent=2,
        )
    )
