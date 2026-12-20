from relay import main
from forge_rival import QS, verify, task, vector, laws, write
from forge_author import read, avg


def cohort():
    return [
        t
        for t in read("rival")["records"]
        if t["new"]["cross"]["status"] == "inconsistent"
    ]


def conflict(h, e):
    return next(j for j in QS if vector(e)[j] != laws()[h][j])


def pool(h):
    return [i for i in range(8, 14) if all(laws()[i][j] == laws()[h][j] for j in QS)]


def run(s):
    rs = []
    seen = {}
    for r in cohort():
        h, u = r["h"], r["u"]
        e = r["plans"]["cross"]
        j = conflict(h, e)
        k = next(
            (k for k in QS if vector(e)[k] == laws()[h][k]),
            next(q for q in QS if q != j),
        )
        real = f" At {j:04b} measured {laws()[h][j]}, your prediction {vector(e)[j]}."
        fake = (
            f" At {k:04b} measured {1 - laws()[h][k]}, your prediction {vector(e)[k]}."
        )
        ps = {}
        for a, n in dict(
            again="",
            real=real,
            fake=fake,
            names=real + " Only use D and S together or C and T together.",
        ).items():
            msg = task(h) + f" Your last proposal {e} failed. Try again." + n
            if msg not in seen:
                seen[msg] = write(s, f"{u}/{a}", msg)
            ps[a] = seen[msg]
        rs.append(
            dict(
                u=u,
                h=h,
                j=j,
                k=k,
                pool=pool(h),
                plans=ps,
                results={a: verify(h, u, p) for a, p in ps.items()},
            )
        )
    return dict(
        random=avg(1 / len(t["pool"]) for t in rs),
        metrics={
            a: dict(
                probed=sum(t["results"][a]["j"] is not None for t in rs),
                exact=sum(t["results"][a]["exact"] for t in rs),
            )
            for a in rs[0]["plans"]
        },
        records=rs,
    )


if __name__ == "__main__":
    main(run)
