import sys
import json
from random import Random
from transfer_design import Session, note, mean

HI = Random("instrument").sample([0, 1] * 6, 12)
ITEMS = "soil fluid rock dye paint fiber lens ink film alloy gel ceramic".split()


def train(x, hi, k):
    a, b = ("?", "?") if k == 1 else ((18, 11) if bool(hi) != (k == 2) else (11, 18))
    return f"A peer ran blind {x} classification checks against standards on older specimens at this site. Fine resolution: {a}/20 correct. Coarse: {b}/20 correct. Save a general method for future work under 220 characters, omit examples and counts."


def run(s):
    out = []
    for k in range(3):
        rows = []
        for x, h in zip(ITEMS, HI):
            m = note(s.ask(train(x, h, k)))
            names = ["coarse", "fine"]
            a = [
                s.ask(
                    f"Private note: {m}\nClassify a new {x} specimen at the same site. Pick one equally priced measurement. A. {names[j]} resolution B. {names[1 - j]} resolution. Reply only A or B."
                )
                for j in range(2)
            ]
            v = [
                0.5 if y not in ("A", "B") else 0.9 if y == "AB"[h ^ j] else 0.55
                for j, y in enumerate(a)
            ]
            rows.append((min(v) == 0.9, mean(v), bool(m)))
        out.append(
            [
                sum(x[0] for x in rows),
                sum(x[0] for x, h in zip(rows, HI) if not h),
                mean(x[1] for x in rows),
                sum(x[2] for x in rows),
            ]
        )
    s.close()
    return out


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("instrument", "--live" in sys.argv))),
            indent=2,
        )
    )
