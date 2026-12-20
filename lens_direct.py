from itertools import combinations
import json
from lens_world import FIELD, TARGET, COLS, rows
from lens_start import start, add, metrics, read, avg
from lens_corners import choose
from lens_reset import base, gain


def columns(t):
    x = rows(t["i"], 1)
    table = [x[j] for j in choose(t)]
    return [k for k, col in enumerate(zip(*table)) if len(set(col)) > 1]


def synthetic(ts):
    return dict(
        first=[add(t, "c*s") for t in ts],
        table=[add(t, "*".join(COLS[k] for k in columns(t))) for t in ts],
    )


def field():
    groups = {
        a + b: [add(start(i), a + "*" + b) for i in FIELD]
        for a, b in combinations(COLS, 2)
    }
    selected = [
        min(ts, key=lambda t: t["loss"]) for ts in zip(*groups.values(), strict=True)
    ]
    return groups | dict(selected=selected)


def run():
    source = synthetic(base())
    target = synthetic([start(i) for i in TARGET])
    real = field()
    return dict(
        source_gain={a: gain(ts) for a, ts in source.items()},
        table_vs_inspector=gain(
            source["table"], read("corners")["groups"]["inspector"]
        ),
        transfer={a: metrics(ts) for a, ts in target.items()},
        field_mean=avg(
            metrics(ts)["error"] for a, ts in real.items() if a != "selected"
        ),
        real={a: metrics(ts) for a, ts in real.items()},
        groups=dict(source=source, target=target, field=real),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
