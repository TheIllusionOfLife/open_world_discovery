import json
from math import ceil
from lever_verify import world, PAIRS, evaluate, means, marginal

ENVS = {
    "stable": (0.9, 0.05, 0.05),
    "middle": (0.6, 0.2, 0.2),
    "volatile": (0.3, 0.3, 0.4),
}
FEES = dict(saved=0, one=1, three=3, random=1, optimal=1)


def payback(base, risk, cost):
    return ceil(cost / (base - risk) - 1e-10) if risk < base else None


def best(z, n):
    return min(z, key=lambda k: z[k] + FEES[k] / n)


def mix(data, w):
    return {
        k: sum(
            p * data[g][k] for p, g in zip(w, ["same", "switch", "other"], strict=True)
        )
        for k in data["same"]
    }


def study(stage, n):
    rows = []
    for i in range(n):
        a, b = PAIRS[i % 12 // 2][:: (-1 if i % 2 else 1)]
        rows.append(evaluate(marginal(world(stage, i)), a, b))
    return rows


def summarize(rows, w):
    z = means([mix(row, w) for row in rows])
    changes = {}
    last = None
    for n in range(1, 257):
        k = best(z, n)
        if k != last:
            changes[n] = k
        last = k
    return dict(
        risk=z,
        threshold={
            k: payback(z["saved"], v, FEES[k]) for k, v in z.items() if k != "saved"
        },
        changes=changes,
    )


def run():
    rows = study("payback", 48)
    return dict(metrics={k: summarize(rows, v) for k, v in ENVS.items()}, records=rows)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
