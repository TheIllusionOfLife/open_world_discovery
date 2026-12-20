import json
from retest_invent import CASES, fits
from muse_menus import avg


def group(name):
    rules = [f"{i:04b}" for i in range(16)]
    if name == "all":
        return rules
    if name == "pilot":
        return [r for r, h in CASES]
    if name == "both":
        return [
            r
            for r in rules
            if all(any(r[j] != r[j ^ mask] for j in range(4)) for mask in [1, 2])
        ]
    if name == "sym":
        return [r for r in rules if r[1] == r[2]]
    raise ValueError(name)


def audit(pop, positions=range(4)):
    rows = []
    for r in pop:
        for h in positions:
            options = [t for t in pop if fits(t, r, h)]
            p = str(int(sum(int(t[h]) for t in options) > len(options) / 2))
            s = r[3 - h] if h in [1, 2] else "0"
            rows.append(
                dict(
                    unique=len(options) == 1,
                    optimal=p == r[h],
                    zero=r[h] == "0",
                    one=r[h] == "1",
                    swap=s == r[h],
                )
            )
    return {k: avg(z[k] for z in rows) for k in rows[0]}


def run():
    sets = {k: group(k) for k in ["all", "both", "pilot", "sym"]}
    return dict(
        metrics={k: audit(v) for k, v in sets.items()},
        groups=sets,
        by_position={k: [audit(v, [j]) for j in range(4)] for k, v in sets.items()},
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
