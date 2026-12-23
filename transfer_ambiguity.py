import json
from statistics import mean
from transfer_access import rules, device, fit, accuracy, report, FAMILIES


def study(f, i):
    d = device(f, i, "ambiguity")
    lib = rules(f)
    y = d.old
    fixed = d.local[:2]
    past = fit(lib, y, d.past)

    def acc(p):
        return accuracy(p, y, d.test)

    single = [
        acc([p] if all(p[x] == y[x] for x in fixed) else fit(lib, y, fixed))
        for p in past
    ]
    return dict(
        single=single[0],
        random=mean(single),
        mask=acc(fit(past, y, fixed)),
        raw=acc(fit(lib, y, d.past + fixed)),
        local=acc(fit(lib, y, d.local)),
        ambiguous=len(past) > 1,
    )


def run(f):
    rows = [study(f, i) for i in range(512)]
    a = report(rows)
    sub = [r for r in rows if r["ambiguous"]]
    gap = a["local"] - a["single"]
    return dict(
        all=a,
        ambiguous=report(sub),
        closure=round((a["mask"] - a["single"]) / gap, 4) if gap > 0 else None,
    )


if __name__ == "__main__":
    print(json.dumps({f: run(f) for f in FAMILIES}, indent=2))
