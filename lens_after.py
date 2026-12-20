from lens_start import read, step
from lens_reset import gain
from relay import main


def initial():
    return dict(
        none=read("reset")["hidden"]["states"],
        mechanic=read("pairs")["groups"]["mechanic"],
        inspector=read("corners")["groups"]["inspector"],
    )


def run(s):
    groups = {}
    extra = {}
    for arm, ts in initial().items():
        out = []
        for t in ts:
            for j in (6, 7):
                t = step(s, f"{arm}/{t['i']}/{j}", t)
            out.append(t)
        groups[arm] = out
        extra[arm] = gain(out, ts)
    return dict(
        extra=extra, overall={a: gain(ts) for a, ts in groups.items()}, groups=groups
    )


if __name__ == "__main__":
    main(run)
