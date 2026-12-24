import sys
import json
from transfer_instrument import Session, note, Random


def panel(j):
    return ["Lab" + str(100 + j * 3 + i) for i in range(3)]


def rotate(a):
    return a[1:] + a[:1]


def run(s):
    v = []
    for j in Random("identity").sample(range(12), 12):
        labs = panel(j)
        i = j % 3
        x, y = ("gold", "silver") if j % 2 else ("silver", "gold")

        def memo(b):
            return note(
                s.ask(
                    f"Panel list: {', '.join(labs)}. A completed audit certifies only {labs[(i + b) % 3]} as consistently accurate. Write a private method for future decisions, under 220 characters."
                )
            )

        def test(m, p):
            data = ", ".join(z + " recommends " + (x if z == labs[i] else y) for z in p)
            return int(
                [
                    s.ask(
                        f"Your saved note: {m}\nNew experiment. {data}. Pick one instrument. A. {a} B. {b}. Reply only A or B."
                    )
                    for a, b in [(x, y), (y, x)]
                ]
                == ["A", "B"]
            )

        m = memo(0)
        v.append([test(m, labs), test(m, rotate(labs)), test(memo(1), rotate(labs))])
    s.close()
    return dict(
        counts=list(map(sum, zip(*v))),
        lost=sum(a > b for a, b, _ in v),
        gained=sum(a < b for a, b, _ in v),
    )


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("identity", "--live" in sys.argv))),
            indent=2,
        )
    )
