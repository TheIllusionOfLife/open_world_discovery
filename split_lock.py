from relay import main
from split_ballot import choose, read, avg, error
from split_author import make, data
from split_select import family
from dissent_field import FINAL


def signed(z, invert):
    g, b = z
    u = (g - b) * (-1 if invert else 1)
    if not u:
        return "unchanged"
    return ("better " if u > 0 else "worse ") + f"{abs(u):.3f}"


def passes(m, keys=("initial", "blank", "invert")):
    return all(round(m[k] - m["plain"], 6) >= 0.3 for k in keys)


def policy(es, r):
    return avg(error(t, r) for t in es)


def freeze(rs):
    ps = {a: [r["pick"][a] for r in rs] for a in rs[0]["pick"]}
    ps.update({a: [a] for a in "DCST"})
    sc = read("select")["scores"]
    ps["linear"] = [min(family(), key=lambda t: sum(v[0] for v in sc[t].values()))]
    fr = read("revise")["records"]
    for a in fr[0]["forms"]:
        ps["free_" + a] = [r["forms"][a] for r in fr]
    return ps


def assess(ps, r):
    scores = {e: error(e, r) for e in sorted(set(sum(ps.values(), [])))}
    return {a: avg(scores[e] for e in es) for a, es in ps.items()} | dict(
        none=r["before"], random=avg(r["loss"]), oracle=min(r["loss"])
    )


def run(s):
    rows = read("ballot")["records"]
    for j, r in enumerate(rows):
        r["missing"] = []
        for a in ["plain", "invert"]:
            opts = [v + " " + signed(r["audit"][v], a == "invert") for v in r["menu"]]
            t = choose(
                s,
                f"{j}/{a}",
                "Auditor translated the development results vs the original formula. Choose the greatest improvement for lower error. ",
                opts,
            )
            if not t:
                r["missing"].append(a)
            r["pick"][a] = r["menu"][opts.index(t)] if t else r["pick"]["initial"]
    ps = freeze(rows)
    metrics = {}
    hold = {}
    for k in FINAL:
        hold[k] = [
            assess(ps, make(data(k, p), f"split/{k}/{p}/{i}"))
            for p in range(1, 5)
            for i in range(24)
        ]
        metrics[k] = {a: avg(r[a] for r in hold[k]) for a in hold[k][0]}
    return dict(
        metrics=metrics,
        passed=all(map(passes, metrics.values())),
        match={
            a: sum(x == y for x, y in zip(es, ps["machine"]))
            for a, es in ps.items()
            if len(es) == 10
        },
        stable={
            a: sum(x == y for x, y in zip(es[::2], es[1::2]))
            for a, es in ps.items()
            if len(es) == 10
        },
        policies=ps,
        records=rows,
        hold=hold,
    )


if __name__ == "__main__":
    main(run)
