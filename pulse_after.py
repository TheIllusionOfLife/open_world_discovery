from pulse_onset import read, step, update
from pulse_mask import hide
from pulse_closed import avg
from relay import main


def deltas(curve):
    return curve[7] - curve[8], curve[8] - curve[9]


def run(s):
    groups = {"closed": read("closed")["states"], "rotate": read("rotate")["states"]}
    groups.update({a: read("mask")["groups"][a] for a in ("visible", "hidden")})
    groups["erase"] = [
        update(t, s.query("26b", f"erase/{t['i']}/9", hide(t, ""), "note", 48))
        for t in groups["closed"]
    ]
    metrics = {}
    for arm, states in groups.items():
        final = []
        for t in states:
            for j in range(len(t["log"]) + 1, 11):
                t = step(s, f"{arm}/{t['i']}/{j}", t)
            final.append(t)
        groups[arm] = final
        first, last = zip(*(deltas(t["curve"]) for t in final))
        metrics[arm] = dict(
            ninth=avg(first),
            tenth=avg(last),
            end=avg(t["loss"] for t in final),
            improved10=sum(x > 0 for x in last),
        )
    return dict(metrics=metrics, groups=groups)


if __name__ == "__main__":
    main(run)
