import sys
import json
from transfer_instrument import Session, note, Random, train


def prompt(x, h, k):
    pre = (
        "In future experiments you can use only one resolution. "
        if k
        else "In future experiments you will study new materials. "
    )
    return pre + train(x, h, 2 if k == 2 else 0)


items = "slate gold lead copper tin shale granite reed limestone iron quartz claystone".split()


def choose(s, m, x):
    names = ["coarse", "fine"]
    return [
        s.ask(
            f"Private note: {m}\nClassify a new {x} specimen at the same site. Pick one equally priced measurement. A. {names[j]} resolution B. {names[1 - j]} resolution. Reply only A or B."
        )
        for j in range(2)
    ]


def run(s):
    out = []
    for k in range(3):
        hits = [0, 0, 0]
        for x, h in zip(items, Random("scarcity").sample([0, 1] * 6, 12), strict=True):
            m = note(s.ask(prompt(x, h, k)))
            hits[h] += choose(s, m, x) == list("AB" if not h else "BA")
            hits[2] += bool(m)
        out.append(hits)
    s.close()
    return out


if __name__ == "__main__":
    from study_quality import report as with_quality

    print(
        json.dumps(
            with_quality(__file__, run(Session("scarcity", "--live" in sys.argv))),
            indent=2,
        )
    )
