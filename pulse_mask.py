from pulse_readers import letter
from pulse_onset import read, prompt, update
from pulse_once import difference
from relay import main


def hide(t, note):
    raw = prompt(t, note)
    pre, tail = raw.split("lower error wins: ", 1)
    log = "; ".join(f"? -> {v}" for _, v in t["log"])
    return (
        pre
        + "lower error wins: "
        + log
        + f"\nBest ? at {t['loss']:.3f} (linear=100).\nMean standardized"
        + tail.split("Mean standardized", 1)[1]
    )


def run(s):
    groups = {"visible": read("readers")["states"]}
    for arm, masked, offset in [
        ("swapped", False, 2),
        ("hidden", True, 0),
        ("hidden_swap", True, 2),
    ]:
        batch = []
        for t in read("closed")["states"]:
            msg = (hide if masked else prompt)(t, letter(t, 9, offset))
            raw = s.query("26b", f"{arm}/{t['i']}", msg, "note", 48)
            batch.append(update(t, raw))
        groups[arm] = batch
    metrics = {}
    for a, group in groups.items():
        d = difference(group, "closed")
        metrics[a] = dict(
            gain=d["mean"],
            valid=sum(t["log"][-1][1] is not None for t in group),
            wins=d["wins"],
            max=max(d["paired"]),
        )
    return dict(metrics=metrics, groups=groups)


if __name__ == "__main__":
    main(run)
