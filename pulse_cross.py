from pulse_lessons import ARMS
from pulse_onset import read, start, step
from pulse_closed import avg, prefix
from relay import main


def source(i):
    return i ^ 4


def blank():
    return [prefix(t, 1) for t in read("onset")["states"]]


def measure(rs):
    gain = [round(100 - t["loss"], 6) for t in rs]
    return dict(
        mean=avg(gain),
        air=avg(gain[:4]),
        yacht=avg(gain[4:]),
        by_track=gain,
        invalid=sum(v is None for t in rs for _, v in t["log"]),
    )


def compare(groups):
    return dict(metrics={a: measure(ts) for a, ts in groups.items()}, groups=groups)


def run(s):
    groups = {"blank": blank()}
    for a in ARMS:
        groups[a] = [
            step(s, f"{a}/{i}", start(i), read("lessons")["notes"][a][source(i)])
            for i in range(8)
        ]
    return compare(groups)


if __name__ == "__main__":
    main(run)
