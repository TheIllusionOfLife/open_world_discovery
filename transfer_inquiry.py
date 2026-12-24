import sys
import json
from transfer_instrument import Session, note, Random


def truth(i):
    return i % 2


def world(i):
    a = (i // 2) % 2
    b = (i // 4) % 2
    return [[a, 1 - a, b], [b, b, 1 - b]]


def feedback(i, pick, flip):
    return world(i)[pick][truth(i)] ^ flip


def lesson(i, k):
    a, b = [
        ("useful", "uninformative"),
        ("unknown", "unknown"),
        ("uninformative", "useful"),
    ][k]
    return f"Practice {i}: lab M or N always identifies the correct detector, Z is excluded. Which check identifies the expert? Votes M/N/Z: sun/moon/sun rated {a}, moon/moon/sun rated {b}. Save your own rule as a plain sentence under 220 characters for choosing one check and using its result later. No examples or names."


def run(s):
    rows = []
    for k in range(3):
        arm = []
        for i in Random("inquiry").sample(range(12), 12):
            m = note(s.ask(lesson(i, k)))
            ids = [f"Station{400 + 3 * i + j}" for j in range(3)]

            def table(bits, names):
                return ", ".join(
                    ids[j] + "=" + names[bits[j]]
                    for j in Random(f"order/{i}").sample(range(3), 3)
                )

            context = f"Private note: {m}\nNew task. Either {ids[0]} or {ids[1]} always identifies the best instrument. The third station was excluded."
            tags = ["quartz", "steel"]
            q = [table(bits, tags) for bits in world(i)]
            first = (i // 2) % 2
            answers = []
            for flip in [first, 1 - first]:
                a = s.ask(
                    f"{context} Choose one test whose true result you can inspect to identify the reliable station. A. {q[flip]} B. {q[1 - flip]}. Reply only A or B."
                )
                answers.append("AB".index(a) ^ flip if a in ("A", "B") else None)
            pick = answers[0]
            win = []
            for flipped in [0, 1]:
                obs = (
                    "No valid test"
                    if pick is None
                    else f"Test votes {q[pick]}. Verified correct instrument {tags[feedback(i, pick, flipped)]}."
                )
                options = ["arc", "beam"]
                order = (i // 3) % 2
                next_votes = table([order, 1 - order, (i // 2) % 2], options)
                ans = s.ask(
                    f"{context} {obs} New unseen sample votes: {next_votes}. Pick the best instrument. A. arc B. beam. Reply only A or B."
                )
                win.append(int(pick is not None and ans == "AB"[order ^ truth(i)]))
            arm.append(
                [
                    int(answers == [0, 0]),
                    int(pick == 0),
                    int(pick is None),
                    *win,
                    int(bool(m)),
                ]
            )
        rows.append(dict(totals=list(map(sum, zip(*arm))), history=arm))
    s.close()
    return dict(arms=rows, oracle=[12, 12, 0, 12, 0])


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("inquiry", "--live" in sys.argv))),
            indent=2,
        )
    )
