import json
from random import Random
from transfer_selection import publish, utility, report, interval


def data(i, seed="exposure"):
    r = Random(f"{seed}/{i}")
    good, f = r.randrange(3), r.randrange(3)
    q = [0.85 if x == good else 0.55 for x in range(3)]

    def draw(j):
        return (j, int(r.random() < q[j]))

    a = [draw(j) for j in range(3) for _ in range(2)]
    z = [[draw(j) for _ in range(20)] for j in range(3)]

    def take(count):
        p = [v for j, x in enumerate(z) for v in x[: count[j]]]
        r.shuffle(p)
        return p

    return q, f, a, take([8] * 3), take([20 if j == f else 2 for j in range(3)])


def study(i):
    q, f, a, b, c = data(i)
    return dict(
        aligned=q[f] > 0.6,
        **{
            k: utility(q, a + p)
            for k, p in dict(
                solo=b,
                omit=[],
                balanced=publish(b),
                uniform=b[:12],
                selected=publish(c),
                random=c[:12],
            ).items()
        },
    )


if __name__ == "__main__":
    rows = [study(i) for i in range(4096)]
    print(
        json.dumps(
            dict(
                all=report(rows),
                groups=[
                    report([r for r in rows if r["aligned"] == b])
                    for b in [True, False]
                ],
                gap95=interval([r["selected"] - r["omit"] for r in rows]),
            ),
            indent=2,
        )
    )
