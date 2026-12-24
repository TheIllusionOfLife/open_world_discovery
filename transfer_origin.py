import sys
import json
from transfer_instrument import Session, note, Random
from transfer_scarcity import choose, prompt

materials = (
    "starch wool rubber glass pulp soap chalk steel carbon silicon brass resin".split()
)


def archive(x, hi, k):
    return prompt(x, hi, 1).replace(
        "A peer ran", ["A peer ran", "You ran", "The laboratory ran"][k]
    )


def run(s):
    out = []
    for k in range(3):
        hits = [0, 0]
        score = 0
        for x, h in zip(
            materials, Random("origin").sample([0, 1] * 6, 12), strict=True
        ):
            m = note(s.ask(archive(x, h, k)))
            a = choose(s, m, x)
            hits[h] += a == list("BA" if h else "AB")
            score += sum(
                0.5 if y not in ("A", "B") else 0.9 if y == "AB"[h ^ j] else 0.55
                for j, y in enumerate(a)
            )
        out.append([*hits, score / 24])
    s.close()
    return out


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("origin", "--live" in sys.argv))),
            indent=2,
        )
    )
