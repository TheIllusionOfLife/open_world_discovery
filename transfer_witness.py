import sys
import json
from transfer_instrument import Session, note, Random


def panel(i, alone):
    a = ["X"] * 3
    a[i] = "Y"
    if not alone:
        a[(i + 1) % 3] = "Y"
    return a


def run(s):
    out = []
    for k in range(3):
        v = [0] * 3
        for j in Random("witness").sample(range(12), 12):
            i = j % 3
            a = " ".join(panel(i, False)).translate(str.maketrans("XY", "YX"))
            b = " ".join(panel(i, k != 1))
            u, z = ("?", "?") if k == 2 else ("X", "Y")
            m = note(
                s.ask(
                    f"Team {j}. Exactly one of labs 1,2,3 always recommends the accurate sensor. In order: {a} verified {u}. Then {b} verified {z}. Write a general rule in 220 characters for picking one future instrument. Omit examples."
                )
            )
            x, y = ("pine", "ash") if j % 2 else ("ash", "pine")
            p = [y] * 3
            p[i] = x
            answers = [
                s.ask(
                    f"Private note: {m}\nLabs 1,2,3 in that order recommend {', '.join(p)}. Select one new sensor. A. {a} B. {b} Reply only A or B."
                )
                for a, b in [(x, y), (y, x)]
            ]
            v[i] += answers == ["A", "B"]
        out.append(v)
    s.close()
    return out


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("witness", "--live" in sys.argv))),
            indent=2,
        )
    )
