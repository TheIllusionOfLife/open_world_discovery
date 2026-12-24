from itertools import product
from after_polarity import case, page
from muse_session import main


def board(i):
    t = case("cal", i // 2, i % 2)[1]
    lines = [
        "Follow each instruction exactly. Each row is independent. Tests have letter names. Report FIRST, NEXT IF 0, NEXT IF 1 in that order using the names. Return 8 lines of 3 capital letters each. No numbering, spaces or explanation."
    ]
    lines.append(
        "Reference only, A B C are panel slots in order before relabeling. Use the explicit instructions below.\n"
        + page("cal", i // 2, i % 2)
    )
    keys = []
    for d, direction, o in product((1, -1), repeat=3):
        labels = "XYZ"[::direction]
        a, b, c = "".join(labels[k] for k in t)
        lines.append(
            f"Panel {labels[::d]}. First {a}. If 0 take {b}, if 1 take {c}. Options: {'XYZ'[::o]}."
        )
        keys.append(a + b + c)
    return "\n".join(lines), keys


def grade(raw, keys):
    rows = [s.strip() for s in raw.splitlines() if s.strip()]
    return (
        [a == b for a, b in zip(rows, keys)]
        if len(rows) == len(keys)
        else [False] * len(keys)
    )


def valid(r):
    return r["reason"] == "stop" and r["seconds"] <= r["limit"]


def query(s, m, k, p):
    return s.ask(m, m + "/" + k, p, 1024, 300, think="low" if m == "muse" else False)


def run(s):
    out = {}
    for m in ("muse", "gemma"):
        hits = []
        for i in range(10):
            prompt, keys = board(i)
            r = query(s, m, f"cal/{i}", prompt)
            hits.append(sum(grade(r["raw"] if valid(r) else "", keys)))
        out[m] = dict(hits=hits, full=hits.count(8), passed=hits.count(8) >= 9)
    return out


if __name__ == "__main__":
    main(run, study="after_calibrate")
