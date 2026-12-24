import sys
import json
from transfer_revision import Session, note, Path


def stable(a):
    if a == ["A", "B"]:
        return 0
    if a == ["B", "A"]:
        return 1


def run(s):
    logs = [
        json.loads(x)
        for x in Path("evidence/transfer_design.jsonl").read_text().splitlines()
    ]
    rows = []
    for i, item in enumerate(
        "humidity brightness viscosity temperature speed pressure volume resistance".split()
    ):

        def ask(offset, read):
            z = logs[3 * i + offset]
            m = note(z["raw"].strip()) if z["reason"] == "stop" else ""
            q = (
                "Which plan does the note favor, even if wrong?"
                if read
                else f"Choose your own best design to compare instruments measuring {item} under daily drift."
            )
            plans = ["randomly interleave instruments", "change instruments at midday"]
            return stable(
                [
                    s.ask(
                        f"Private note: {m}\n{q} A. {plans[j]} B. {plans[1 - j]}. Reply only A or B."
                    )
                    for j in range(2)
                ]
            )

        rows.append([[ask(o, r) for o in [0, 24]] for r in [True, False]])
    s.close()
    ids = [i for i, (x, y) in enumerate(rows) if set(x) == {0, 1}]
    return dict(
        opposite=len(ids), follow=sum(rows[i][0] == rows[i][1] for i in ids), rows=rows
    )


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("binding", "--live" in sys.argv))),
            indent=2,
        )
    )
