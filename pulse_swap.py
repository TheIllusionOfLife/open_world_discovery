from pulse_cross import source, compare
from pulse_onset import read, start, step
from relay import main


def shift(i):
    return (source(i) // 4) * 4 + (i + 1) % 4


def note(arm, i):
    if arm == "teacher":
        return "Inspect each input's residual thirds. Look for a single curved response with the strongest reversal. Prefer a simple bend over another product."
    return read("lessons")["notes"][arm][shift(i)]


def run(s):
    return compare(
        {
            a: [step(s, f"{a}/{i}", start(i), note(a, i)) for i in range(8)]
            for a in ("rotate", "hidden", "teacher")
        }
    )


if __name__ == "__main__":
    main(run)
