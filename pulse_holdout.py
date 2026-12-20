import json
from pulse_onset import read
from pulse_closed import avg, prefix
from pulse_domains import IDS, loss


def freeze(ts, n):
    if [t["i"] for t in ts] != list(IDS) or any(len(t["log"]) != n for t in ts):
        raise ValueError("unpaired or different budget")
    return [t["best"] for t in ts]


def choices():
    out = {
        a: freeze(read(a)["states"], 8)
        for a in ("closed", "once", "repeat", "rotate", "timing", "chatter")
    }
    out["routed"] = freeze(read("timing")["routed"], 8)
    out["simple"] = freeze(read("rule")["simple8"], 8)
    for a, ts in (read("mask")["groups"] | read("rule")["groups"]).items():
        out[a] = freeze(ts, 9)
    for a, ts in read("after")["groups"].items():
        out[a + "10"] = freeze(ts, 10)
        if a in ("closed", "erase"):
            out[a + "9"] = freeze([prefix(t, 9) for t in ts], 9)
    for a, ts in read("withdraw")["groups"].items():
        out["transfer_" + a] = freeze(ts, 3)
        out["first_" + a] = freeze([prefix(t, 1) for t in ts], 1)
    return out


def score(i, x):
    try:
        return round(100 * loss(i, x, True) / loss(i, "0", True), 6), False
    except ValueError:
        return 100, True


def passes(deltas, transfer=False):
    return len(deltas) == 2 and all(
        len(d) == 8 and min(avg(d[:4]), avg(d[4:])) > 0 and (transfer or avg(d) >= 1)
        for d in deltas
    )


def stats(d):
    return dict(
        mean=avg(d),
        air=avg(d[:4]),
        yacht=avg(d[4:]),
        stalled=avg(d[i] for i in read("onset")["stalled"]),
        tracks=d,
    )


def run():
    paths = choices()
    scores = {}
    fallback = {}
    for a, xs in paths.items():
        vals, invalid = zip(*(score(i, x) for i, x in enumerate(xs)))
        scores[a] = stats(list(vals))
        if any(invalid):
            fallback[a] = [i for i in IDS if invalid[i]]

    def diff(a, b):
        return [
            round(y - x, 6)
            for x, y in zip(scores[a]["tracks"], scores[b]["tracks"], strict=True)
        ]

    comparisons = {}

    def contrast(a, bs):
        ds = [diff(a, b) for b in bs]
        for b, d in zip(bs, ds, strict=True):
            comparisons[a + "_vs_" + b] = stats(d)
        return ds

    decision = dict(rotate=passes(contrast("rotate", ["closed", "once"])))
    contrast("rotate", ["repeat", "chatter", "simple"])
    for a in ("rotate", "hidden"):
        decision["transfer_" + a] = passes(
            contrast("transfer_" + a, ["transfer_closed", "transfer_blank"]), True
        )
    for a in (
        "visible",
        "hidden",
        "swapped",
        "hidden_swap",
        "erase9",
        "closed9",
        "general",
        "tutor",
        "rule",
        "tutor_rule",
        "direct",
    ):
        contrast(a, ["closed"])
    contrast("hidden", ["erase9", "visible", "hidden_swap"])
    contrast("rule", ["direct", "tutor_rule"])
    for a in read("withdraw")["groups"]:
        contrast("transfer_" + a, ["first_" + a])
    return dict(
        decision=decision,
        fallback=fallback,
        comparisons=comparisons,
        scores=scores,
        paths=paths,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
