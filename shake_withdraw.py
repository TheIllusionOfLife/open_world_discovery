from random import Random
from statistics import mean
from shake_plateau import saved, step, update
from relay import main

ARMS = ("continue", "noise", "other", "personal")


def restore(t, arm):
    branch = "controls" if arm in ("continue", "noise") else "letters"
    r = saved(branch)["rows"][arm][t["i"]]
    state = update(t, r["expr"])
    if state["best"] != r["best"] or r["i"] != t["i"]:
        raise ValueError("checkpoint mismatch")
    return state


def changes(base, pulse, final):
    return dict(
        total=round(base - final, 6),
        pulse=round(base - pulse, 6),
        after=round(pulse - final, 6),
    )


def summarize(rs):
    subset = [r for r in rs if r["stalled"]]
    return {
        k: round(mean(r[k] for r in rs), 6) for k in ("total", "pulse", "after")
    } | dict(
        stalled_total=round(mean(r["total"] for r in subset), 6),
        stalled_after=round(mean(r["after"] for r in subset), 6),
        improved_again=sum(r["after"] >= 0.05 for r in subset),
    )


def run(s):
    rows = {a: [] for a in ARMS}
    for t in saved("plateau")["traces"]:
        i = t["i"]
        for a in Random(f"withdraw/{i}").sample(ARMS, len(ARMS)):
            first = restore(t, a)
            second = step(s, f"{i}/{a}/8", first)
            final = step(s, f"{i}/{a}/9", second)
            rows[a].append(
                changes(t["loss"], first["loss"], final["loss"])
                | dict(
                    i=i,
                    stalled=t["stalled"],
                    best=final["best"],
                    history=final["history"][-3:],
                )
            )
    return dict(summary={a: summarize(rs) for a, rs in rows.items()}, rows=rows)


if __name__ == "__main__":
    main(run)
