from pulse_novelty import CARDS
from pulse_repeat import compare
from pulse_once import difference
from pulse_closed import avg
from relay import main


def rotate(t, j):
    return CARDS[(t["i"] + 1) % 4] if j == 7 else ""


def run(s):
    result = compare(s, rotate)
    rows = result["states"]
    ds = difference(rows, "closed")["paired"]
    result["summary"].update(
        vs_repeat=difference(rows, "repeat"), vs_closed_without4=avg(ds[:4] + ds[5:])
    )
    return result


if __name__ == "__main__":
    main(run)
