from pulse_closed import extend, read, prefix, summary
from pulse_once import note, difference
from pulse_rotate import rotate
from relay import main


def route(early, delayed, ids):
    return [
        x if i in ids else y
        for i, (x, y) in enumerate(zip(early, delayed, strict=True))
    ]


def late(t, j):
    return note(t, j - 1) or rotate(t, j - 1)


def run(s):
    out = extend(s, [prefix(t, 5) for t in read("closed")["states"]], late)
    mixed = route(read("rotate")["states"], out["states"], read("onset")["stalled"])
    out["summary"].update(
        vs_early=difference(out["states"], "rotate"), routed=summary(mixed)
    )
    return out | dict(routed=mixed)


if __name__ == "__main__":
    main(run)
