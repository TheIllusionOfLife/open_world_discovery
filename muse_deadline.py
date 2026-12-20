import json
from functools import cache
from muse_menus import read, avg
from muse_session import METHODS, MODELS, passed


def deploy(r, t, a):
    if r["choice"] and r["seconds"] <= t:
        return (r["hit"], r["loss"], r["seconds"])
    p = {"random": (0.125, readloss()), "count": (1, 0), "none": (0, 1)}
    return (*p[a], min(r["seconds"], t))


@cache
def readloss():
    return read("menus")["metrics"]["cal"]["random_loss"]


def bounds(rs):
    return [avg(r["hit"] for r in rs), avg(r["hit"] or r["choice"] is None for r in rs)]


def run():
    rs = read("session")["records"]

    def assess(z, t, a):
        rate, loss, seconds = map(avg, zip(*(deploy(r, t, a) for r in z)))
        return dict(rate=rate, loss=loss, seconds=seconds)

    rows = []
    for m in MODELS:
        groups = {
            k: [r for r in rs if r["model"] == m and r["a"] == k] for k in METHODS
        }
        for t in [10, 15, 25, 45]:
            for a in ["none", "random", "count"]:

                def calc(i):
                    return {
                        k: assess([r for r in z if r["i"] != i], t, a)
                        for k, z in groups.items()
                    }

                u = calc(None)
                rows.append(
                    dict(
                        model=m,
                        t=t,
                        a=a,
                        result=u,
                        passes=passed(u),
                        loo=sum(passed(calc(i)) for i in range(8)),
                        bounds={k: bounds(z) for k, z in groups.items()},
                    )
                )
    return dict(
        metrics=[r for r in rows if r["t"] == 15 and r["a"] == "random"], records=rows
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
