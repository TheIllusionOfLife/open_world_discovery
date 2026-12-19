"""Separate checking a message, selecting its scope and executing the chosen rule."""

from itertools import permutations
from statistics import mean
from relay import main


def case(i):
    o = "".join(list(permutations("ABC"))[i])
    j = i % 3
    return dict(order=o, index=j, stable=o[j], moving=o[(j + 1) % 3])


def memory(a, v, j):
    if a == "private":
        return ""
    if a == "fact":
        return "Practice winner: " + "ABC"[j]
    msg = f"Reuse position {j + 1}."
    if a == "store":
        return msg
    return (msg if v == "A" else "Advice failed.") + (
        " Only use positions if slots persist." if a == "scope" else ""
    )


def run(s):
    rows = []
    for i in range(6):
        x = case(i)
        j = x["index"]
        v = s.query(
            "26b",
            f"{i}/check",
            f"Practice order A B C, winner {'ABC'[j]}. Does position {j + 1} work? A yes B no. Reply A or B.",
        )
        for k in ("stable", "moving"):
            ctx = (
                "Slots persist. Labels change."
                if k == "stable"
                else "Labels persist. Slots change."
            )
            for a in ("private", "fact", "store", "check", "scope", "forced"):
                msg = memory(a, v, j)
                header = f"Lab convention: {ctx} Old winning label {x['moving']}. Current order {' '.join(x['order'])}."
                q = f"{header} Record: {msg} Choose rule A reuse position, B reuse old label. Reply A or B only."
                rule = "A" if k == "stable" else "B"
                use = rule if a == "forced" else s.query("26b", f"{i}/{k}/{a}", q)
                action = x["moving"]
                if a == "forced":
                    action = s.query(
                        "26b",
                        f"{i}/{k}/execute",
                        f"{header} Required: "
                        + (msg if k == "stable" else "Use old label.")
                        + " Reply with only the winning label A, B or C.",
                    )
                elif use == "A" and a not in ("private", "fact") and "Reuse" in msg:
                    action = x["stable"]
                rows.append(
                    dict(
                        block=i,
                        arm=a,
                        context=k,
                        check=v,
                        use=use,
                        correct=rule == use,
                        hit=action == x[k],
                        action=action,
                        **x,
                    )
                )
    return dict(
        summary={
            a: {
                k: mean(r[field] for r in rows if r["arm"] == a and r["context"] == k)
                for k, field in [("stable", "hit"), ("moving", "hit")]
            }
            for a in sorted({r["arm"] for r in rows})
        },
        rows=rows,
    )


if __name__ == "__main__":
    main(run)
