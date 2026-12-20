import json
from collections import Counter
from math import ceil
from statistics import mean, variance, NormalDist
from cycle_replay import read, contrast
from cycle_adapt import run as decompose


def strata(x):
    if len(x) != 12:
        raise ValueError("require twelve paired blocks")
    return [x[k::4] for k in range(4)]


def interval(x, alpha):
    dist = Counter({0: 1})
    for group in strata(x):
        for _ in group:
            nxt = Counter()
            for v, n in dist.items():
                for obs in group:
                    nxt[v + obs] += n
            dist = nxt

    def quantile(q):
        n = 0
        for v in sorted(dist):
            n += dist[v]
            if n >= q * dist.total():
                return v / len(x)

    return [quantile(q) for q in (alpha / 2, 1 - alpha / 2)]


def need(x):
    var = mean(variance(g) for g in strata(x))
    z = NormalDist().inv_cdf
    return 4 * ceil(var * ((z(0.9875) + z(0.90)) / 0.03) ** 2 / 4) if var else None


def run():
    out = {}
    for a, b in [
        ("address", "practice"),
        ("address", "replay"),
        ("replay", "practice"),
    ]:
        x = contrast(read(a), read(b))["by_block"]
        out[a + "-" + b] = dict(
            delta=mean(x),
            interval=interval(x, 0.025 if a == "address" else 0.05),
            delete_one=[mean(x[:i] + x[i + 1 :]) for i in range(len(x))],
        )
        if a == "address":
            out[a + "-" + b]["blocks"] = need(x)
    for a in ("address", "replay"):
        x = decompose()[a]["paired"]
        out[a + "-adaptation"] = dict(delta=mean(x), interval=interval(x, 0.05))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
