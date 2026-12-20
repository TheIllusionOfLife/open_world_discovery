from pulse_closed import read, prefix, extend
from pulse_once import note, difference
from relay import main


def fork():
    return [prefix(t, 6) for t in read("once")["states"]]


def repeat(t, j):
    return note(t, 5) if j == 7 else ""


def compare(s, fn):
    result = extend(s, fork(), fn)
    states = result["states"]
    result["summary"].update(
        vs_once=difference(states, "once"),
        accepted7=[t["i"] for t in states if t["curve"][6] < t["curve"][5]],
    )
    return result


def run(s):
    return compare(s, repeat)


if __name__ == "__main__":
    main(run)
