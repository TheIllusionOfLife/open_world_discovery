from muse_session import main
from muse_arena import world, IDS, pick as pick, cost, mistakes, cut, avg
from muse_carry import bundle, ARMS, MODELS
from muse_draft import DESC
from muse_line import tail
from muse_menus import LABELS


def play(m, y, choose):
    a = choose(0, IDS, IDS)
    parts = cut(IDS, m[a]) if a is not None else [IDS]
    rows = []
    for g in parts:
        b = choose(1, g, [v for v in IDS if v != a])
        cells = cut(g, m[b]) if b is not None else [g]
        rows.append(dict(ids=g, second=b, miss=sum(mistakes(y, z) for z in cells)))
    return dict(
        first=a,
        branches=rows,
        complete=sum(
            len(r["ids"]) for r in rows if a is not None and r["second"] is not None
        )
        / 8,
        switch=int(len({r["second"] for r in rows if r["second"] is not None}) == 2),
        loss=100 * sum(r["miss"] for r in rows) / 24,
    )


def prompt(m, y, ids, avail, rule, step=0):
    def col(z):
        return "".join(z[i] for i in ids)

    return (
        "Each column lists binary outcomes across the same equally likely surviving laws. Pick a test to reduce final target majority-vote errors. Tests: "
        + " ".join(LABELS[v] + ":" + col(m[v]) for v in avail)
        + ". Targets: "
        + " ".join(map(col, y))
        + ". Tests left: "
        + str(2 - step)
        + ". "
        + ("Saved step: " + DESC[rule] + ". " if rule else "")
        + "Reply with one available test letter only."
    )


def run(s):
    m, y = world("direct", 0)
    cache = {}
    rows = []
    metrics = {}
    for model in MODELS:
        for a in ["wipe", *ARMS]:
            vals = []
            for r in bundle():
                if r["model"] != model:
                    continue
                p = r["plans"].get(a)

                def choose(j, z, avail):
                    msg = prompt(m, y, z, avail, p[j] if p else None, j)
                    key = (model, msg)
                    if key not in cache:
                        t = s.ask(
                            model,
                            f"{model}/{len(cache)}",
                            msg,
                            limit=90,
                            think=False if model == "gemma" else "low",
                        )
                        v = (
                            tail(t["raw"])
                            if t["reason"] == "stop" and t["seconds"] <= 90
                            else None
                        )
                        cache[key] = (
                            LABELS.index(v) if v and LABELS.index(v) in avail else None
                        )
                    return cache[key]

                result = play(m, y, choose)
                vals.append(result)
                rows.append(dict(model=model, a=a, i=r["i"], plan=p, result=result))
            metrics[model + "/" + a] = {
                k: avg(r[k] for r in vals) for k in ("loss", "complete", "switch")
            }
            if a != "wipe":
                metrics[model + "/" + a]["machine"] = avg(
                    cost(m, y, r["plans"][a]) for r in bundle() if r["model"] == model
                )
    return dict(metrics=metrics, m=m, y=y, records=rows)


if __name__ == "__main__":
    main(run)
