from pulse_onset import read, start, profile, update
from pulse_once import difference
from pulse_mask import hide
from pulse_swap import note
from pulse_cross import measure
from relay import main


def rank(table):
    def bend(k):
        a, b, c = table[k]
        return abs(a + c - 2 * b)

    return sorted(table, key=bend, reverse=True)


def candidates(i):
    columns = profile(start(i))
    return ([f"{x}*{x}" for x in columns] + [f"abs({x}-1.5)" for x in rank(columns)])[
        :8
    ]


def simple(i):
    t = start(i)
    for expr in candidates(i):
        t = update(t, expr)
    return t


def message(role, concrete):
    return ("I am a statistics tutor. " if role else "") + (
        note("teacher", 0)
        if concrete
        else "You have another chance to improve this result. Take your time, consider the available information carefully and give it your best effort."
    )


def direct(t):
    x = rank(profile(t))[0]
    return update(t, f"{x}*{x}")


def run(s):
    base = read("closed")["states"]
    groups = {"direct": [direct(t) for t in base]}
    for a, role, concrete in [
        ("general", False, False),
        ("tutor", True, False),
        ("rule", False, True),
        ("tutor_rule", True, True),
    ]:
        groups[a] = [
            update(
                t,
                s.query(
                    "26b", f"{a}/{t['i']}", hide(t, message(role, concrete)), "note", 48
                ),
            )
            for t in base
        ]
    simple8 = [simple(i) for i in range(8)]
    return dict(
        metrics={a: difference(ts, "closed") for a, ts in groups.items()},
        simple=measure(simple8),
        groups=groups,
        simple8=simple8,
    )


if __name__ == "__main__":
    main(run)
