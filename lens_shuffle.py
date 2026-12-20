from random import Random
from functools import partial
from lens_world import errors, rows
from lens_miss import worst, report
from lens_sample import pick
from lens_reset import trial
from relay import main


def changed(t, arm):
    i = t["i"]
    if arm in ("miss", "sample"):
        ids = pick(i) if arm == "sample" else worst(errors(i, t["best"]))
        return report(t, ids, offset=2)
    ids = Random(f"{arm}-{i}").sample(range(len(rows(i, 1))), 4)
    return report(t, ids)


def run(s):
    groups = {
        a: trial(s, a, partial(changed, arm=a))
        for a in ("miss", "sample", "new1", "new2")
    }
    return dict(
        metrics={a: r["gain"] for a, r in groups.items()},
        groups={a: r["states"] for a, r in groups.items()},
    )


if __name__ == "__main__":
    main(run)
