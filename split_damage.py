import json
from split_field import DEV, data, draw, describe, bits, avg, result as result


def change(old, new, y, n):
    return (
        100 * ((old ^ y) & (old ^ new)).bit_count() / n,
        100 * ((new ^ y) & (old ^ new)).bit_count() / n,
    )


def audit(k, i):
    r = draw(k, 2, i)
    d, src, test = data(k, 2)
    base = [(src[j][0], src[j][1] > r["cut"]) for j in r["ids"][:8]]
    candidates = r["ids"][8:]
    pool = [src[j][0] for j in candidates]
    xs = [x for x, y in test]
    truth = bits(y > r["cut"] for x, y in test)
    z = describe(base, pool, xs, d)
    delta = [
        change(z["before"], v[src[j][1] > r["cut"]], truth, len(test))
        for j, v in zip(candidates, z["pred"], strict=True)
    ]

    def scores(rows):
        return [u[1] for u in describe(base, pool, rows, d)["x"]]

    def pair(weights):
        good = [v for v, w in zip(delta, weights) if w == max(weights)]
        a, b = map(avg, zip(*good))
        return a, b, round(a - b, 6)

    arms = dict(
        target=pair([u[1] for u in z["x"]]),
        source=pair(scores([x for x, y in src])),
        cube=pair(scores(range(1 << d))),
        random=pair([1] * 12),
        vote=pair([u[0] for u in z["x"]]),
    )
    return dict(i=i, committee=r["committee"], before=r["before"], arms=arms)


def report(rows):
    if not rows:
        return None
    return dict(
        n=len(rows),
        **{
            a: list(map(avg, zip(*(r["arms"][a] for r in rows))))
            for a in rows[0]["arms"]
        },
    )


def run():
    records = {k: [audit(k, i) for i in range(64)] for k in DEV}
    rows = sum(records.values(), [])
    return dict(
        metrics={k: report(rs) for k, rs in records.items()}
        | {
            a: report([r for r in rows if (r["committee"] == 1) == b])
            for a, b in (("single", True), ("many", False))
        },
        records=records,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
