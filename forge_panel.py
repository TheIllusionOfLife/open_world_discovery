import json
from random import Random
from statistics import median
from forge_author import DEV, loss, read, avg, value


def extreme(v, n):
    t = sorted(v)
    return t[: n // 2] + t[-n // 2 :]


def account(old, new, p):
    return [old + p * (new - old), p * int(new > old), (1 - p) * int(new < old)]


def compare(r, q, tr, te):
    e = r["e"]
    v = [round(loss(q, t) - loss(e, t), 6) for t in tr]
    blocks = [[z for z, t in zip(v, tr, strict=True) if t["k"] == k] for k in DEV]
    blocks = [sorted(row, key=lambda z, c=median(row): abs(z - c)) for row in blocks]

    def take(v):
        return int(sum(v) < -1e-7)

    choices = dict(keep=0, full=take(v))
    for n in (6, 12, 24):
        choices[f"two{n}"] = take(extreme(v, n))
        choices[f"center{n}"] = take(sum((row[: n // 3] for row in blocks), []))
        for a, pool in (("random", v), ("changed", [u for u in v if u])):
            rng = Random(f"{r['i']}/{q}/{n}/{a}")
            choices[a + str(n)] = avg(
                take(rng.sample(pool, min(n, len(pool)))) for _ in range(32)
            )
    return dict(i=r["i"], q=q, old=value(e, te), new=r["options"][q][1], p=choices)


def run():
    x = read("author")
    rs = [
        compare(r, q, x["train"], x["test"])
        for r in read("room")["records"]
        for q in r["options"]
    ]
    return dict(
        metrics={
            a: list(
                map(avg, zip(*(account(t["old"], t["new"], t["p"][a]) for t in rs)))
            )
            for a in rs[0]["p"]
        },
        records=rs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
