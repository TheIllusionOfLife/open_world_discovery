import json
from math import sqrt
from random import Random
from functools import cache
from pulse_domains import err, parts, group, name
from pulse_closed import avg
from shake_audit import pack
from shake_plateau import ROOT


@cache
def saved():
    return json.loads((ROOT / "pulse_holdout.json").read_text())


def omit(d):
    return [avg(d[:i] + d[i + 1 :]) for i in range(len(d))]


def rmse(table, ids):
    return round(sqrt(sum(table[i][0] for i in ids) / sum(table[i][1] for i in ids)), 6)


@cache
def blocks(a, i):
    expr = "0" if a == "linear" else saved()["paths"][a][i]
    keys = [group(i, r) for r in parts(i)[2]]
    return pack(err(i, expr, True), keys)


@cache
def values(a, i, ids):
    return round(100 * rmse(blocks(a, i), ids) / rmse(blocks("linear", i), ids), 6)


def analyze(a, b, start):
    domain = range(start, start + 4)
    k = len(blocks("linear", start))

    def delta(idx):
        return avg(round(values(b, i, idx) - values(a, i, idx), 6) for i in domain)

    indices = tuple(range(k))
    missing = [delta(indices[:j] + indices[j + 1 :]) for j in indices]
    rng = Random("pulse/" + name(start))
    draws = sorted(delta(tuple(rng.choices(indices, k=k))) for _ in range(2000))
    return dict(
        full=delta(indices),
        groups=k,
        without_group=[min(missing), max(missing)],
        resampled=[draws[49], draws[1949]],
    )


def run():
    if saved()["fallback"]:
        raise ValueError("fallback requires separate handling")
    out = {}
    for a, b in [
        ("rotate", "closed"),
        ("rotate", "once"),
        ("rotate", "simple"),
        ("transfer_rotate", "transfer_closed"),
        ("transfer_rotate", "transfer_blank"),
        ("transfer_hidden", "transfer_closed"),
        ("hidden", "closed"),
        ("rule", "closed"),
        ("rule", "direct"),
    ]:
        key = a + "_vs_" + b
        ref = saved()["comparisons"][key]
        result = dict(without_track=omit(ref["tracks"]))
        for i in (0, 4):
            result[name(i)] = analyze(a, b, i)
            if result[name(i)]["full"] != ref[name(i)]:
                raise ValueError("misaligned holdout")
        out[key] = result
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
