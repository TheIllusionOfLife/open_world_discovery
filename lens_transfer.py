from lens_world import TARGET
from lens_start import read, step, start, metrics
from lens_lesson import ARMS
from relay import main


def lesson(a, i):
    return "" if a == "blank" else read("lesson")["notes"][a][i - 12]


def compare(s, arms, ids, note):
    groups = {a: [step(s, f"{a}/{i}", start(i), note(a, i)) for i in ids] for a in arms}
    return dict(metrics={a: metrics(ts) for a, ts in groups.items()}, groups=groups)


def run(s):
    return compare(s, ("blank", *ARMS), TARGET, lesson)


if __name__ == "__main__":
    main(run)
