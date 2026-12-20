import json
from lens_world import SOURCE, TARGET, FIELD, score, FAMILIES
from lens_start import read, avg


def freeze(ts, ids, budget):
    if [t["i"] for t in ts] != list(ids) or any(len(t["log"]) != budget for t in ts):
        raise ValueError("misalignment")
    return [t["best"] for t in ts]


def choices():
    groups = {"source": {}, "target": {}, "field": {}}

    def save(section, ids, budget, arms, prefix=""):
        for a, ts in arms.items():
            key = prefix + a
            if key in groups[section]:
                raise ValueError(key)
            groups[section][key] = freeze(ts, ids, budget)

    save("source", SOURCE, 4, {"base": read("start")["states"]})
    save("source", SOURCE, 5, {a: r["states"] for a, r in read("reset").items()})
    save("source", SOURCE, 5, {a: read(a)["states"] for a in ("miss", "sample")})
    for n in ("pairs", "corners", "shuffle", "after"):
        save("source", SOURCE, 7 if n == "after" else 5, read(n)["groups"], n + "_")
    save("target", TARGET, 1, read("transfer")["groups"])
    save("target", TARGET, 1, read("route")["groups"], "shift_")
    save("field", FIELD, 1, read("field")["groups"])
    for k, ids in [("source", SOURCE), ("target", TARGET), ("field", FIELD)]:
        save(k, ids, 5 if k == "source" else 1, read("direct")["groups"][k], "direct_")
    return groups


def held(i, x):
    try:
        return score(i, x, True), False
    except ValueError:
        return 100, True


def family(d):
    return {a: avg(d[j::4]) for j, a in enumerate(FAMILIES)}


def passes(ds):
    return len(ds) == 2 and all(
        len(d) == 12 and avg(d) >= 2 and sum(v > 0 for v in family(d).values()) >= 3
        for d in ds
    )


def stats(k, d):
    if k == "field":
        by = {"auto": avg(d[:4]), "wine": avg(d[4:])}
    else:
        by = family(d)
    if k == "source":
        by["stalled"] = avg(d[i] for i in read("start")["stalled"])
    return dict(mean=avg(d), by=by, tracks=d)


def run():
    paths = choices()
    scores = {}
    fallback = []
    for k, ids in [("source", SOURCE), ("target", TARGET), ("field", FIELD)]:
        scores[k] = {}
        for a, xs in paths[k].items():
            d = []
            for i, x in zip(ids, xs, strict=True):
                v, failed = held(i, x)
                if failed:
                    fallback.append([k, a, i])
                d.append(v)
            scores[k][a] = stats(k, d)
    contrasts = {}

    def contrast(k, a, *controls):
        result = []
        for b in controls:
            d = [
                round(y - x, 6)
                for x, y in zip(
                    scores[k][a]["tracks"], scores[k][b]["tracks"], strict=True
                )
            ]
            contrasts[f"{k}/{a}-{b}"] = stats(k, d)
            result.append(d)
        return result

    main = passes(contrast("source", "miss", "hidden", "sample"))
    transfer = passes(contrast("target", "tested", "plain", "blank"))
    contrast(
        "source",
        "corners_inspector",
        "base",
        "hidden",
        "corners_random",
        "corners_operator",
        "direct_table",
    )
    contrast("source", "pairs_mechanic", "base", "pairs_operator")
    contrast("source", "after_inspector", "corners_inspector")
    contrast("source", "after_mechanic", "pairs_mechanic")
    contrast("target", "tested", "shift_tested", "none", "direct_table")
    contrast("field", "tester", "operator", "blank", "direct_cs", "direct_selected")
    contrast("field", "tested", "plain", "blank")
    return dict(
        decision=dict(miss=main, transfer=transfer),
        fallback=fallback,
        contrasts=contrasts,
        scores=scores,
        paths=paths,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
