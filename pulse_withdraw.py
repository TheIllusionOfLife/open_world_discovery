from pulse_cross import compare
from pulse_closed import prefix, avg
from pulse_onset import read, step
from relay import main


def initial():
    return read("cross")["groups"] | {
        ("shift_" + a if a != "teacher" else a): ts
        for a, ts in read("swap")["groups"].items()
    }


def extra(ts):
    return avg(t["curve"][0] - t["curve"][2] for t in ts)


def run(s):
    groups = {"blank": [prefix(t, 3) for t in read("onset")["states"]]}
    for a, ts in initial().items():
        if a == "blank":
            continue
        groups[a] = []
        for t in ts:
            for j in (2, 3):
                t = step(s, f"{a}/{t['i']}/{j}", t)
            groups[a].append(t)
    return dict(extra={a: extra(ts) for a, ts in groups.items()}) | compare(groups)


if __name__ == "__main__":
    main(run)
