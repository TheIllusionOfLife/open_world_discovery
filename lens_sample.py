from random import Random
from lens_world import rows
from lens_miss import report, test_note
from lens_reset import gain
from lens_start import read
from relay import main


def pick(i):
    return Random(f"sample-{i}").sample(range(len(rows(i, 1))), 4)


def run(s):
    r = test_note(s, "sample", lambda t: report(t, pick(t["i"])))
    return dict(miss_vs_sample=gain(read("miss")["states"], r["states"])) | r


if __name__ == "__main__":
    main(run)
