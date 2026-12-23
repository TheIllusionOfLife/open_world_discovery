import json
import sys
from transfer_teach import Session
from transfer_inquiry import lesson
from transfer_teach import note, Random


def decode(x, j):
    return "AB".index(x) ^ j if x in ("A", "B") else None


def panel(i):
    ids = [f"R{710 + 3 * i + j}" for j in range(3)]
    x = (i // 2) % 2
    y = (i // 4) % 2
    return ids, [[x, 1 - x, y], [y, y, x]], i % 2, (i % 2) ^ x


def table(i, v, names=("red", "blue")):
    ids = panel(i)[0]
    return ", ".join(
        ids[j] + "=" + names[v[j]] for j in Random(f"forecast/{i}").sample(range(3), 3)
    )


def context(i):
    a = panel(i)[0]
    return f"Exactly one of {a[0]} and {a[1]} is always accurate. The third station is ruled out."


def summarize(rows):
    return list(map(sum, zip(*rows)))


def run(s):
    rows = [[], []]
    for i in range(12):
        ids, bits, h, truth = panel(i)
        m = note(s.ask(lesson(i, 0)))
        tests = [table(i, v) for v in bits]
        q = f"Private rule: {m}\n{context(i)} Test U: {tests[0]}. Test V: {tests[1]}."
        for k, task in enumerate(
            [
                f"Predict the results of U then V if {ids[0]} is accurate, then U and V if {ids[1]} is accurate. Reply only four color words in that order.",
                "Restate all station names and available color names, without reasoning. Use at most six words.",
            ]
        ):
            prep = s.ask(q + " " + task)
            names = ["U", "V"]
            a = [
                decode(
                    s.ask(
                        f"{q} Your scratch note: {prep}\nWhich test result will identify the accurate station? A. {names[j]} B. {names[1 - j]}. Reply only A or B."
                    ),
                    j,
                )
                for j in (i % 2, 1 - i % 2)
            ]
            p = a[0]
            obs = (
                "No test."
                if p is None
                else tests[p] + " verified " + ("red", "blue")[bits[p][h]]
            )
            new = table(i, [i // 2 % 2, 1 - i // 2 % 2, i // 4 % 2], ("arc", "beam"))
            ans = s.ask(
                f"{context(i)} Your rule: {m}\nObserved: {obs}. New sample: {new}. Best instrument? A. arc B. beam. Reply only A or B."
            )
            target = [("red", "blue")[v[j]] for j in range(2) for v in bits]
            rows[k].append(
                [
                    int(a == [0, 0]),
                    int(p == 0),
                    int(p is not None and decode(ans, 0) == truth),
                    int(prep.lower().replace(",", " ").split() == target),
                    int(p is None),
                ]
            )
    s.close()
    return [summarize(v) for v in rows]


if __name__ == "__main__":
    print(json.dumps(run(Session("forecast", "--live" in sys.argv)), indent=2))
