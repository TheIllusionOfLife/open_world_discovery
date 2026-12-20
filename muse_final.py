import json
from hashlib import sha256
from collections import Counter
from muse_mix import samples, mix
from muse_arena import world, avg, pick, cost, POLICIES
from muse_carry import bundle
from muse_menus import ROOT, read
from muse_session import MODELS, VERSION
from muse_expand import infer, known, novel, observe, OPS

PINS = {
    "coach": "f60604915b2c0383a1d26aaab93efb0731817e4b4c19bfbbe09b797ea4cacfef",
    "witness": "81a7827bf0ef5a89fcb0528fb96009e7f595ef4a9448907db5385900b2f62cee",
    "mix": "016f2c896e10b94abb3269ea2ffcbf8fb65dcf23528c3a1736770708c86e01d9",
    "execute": "133ae75f90843f7408990d341b229120a9fcb5bcb8d3eb386f0b8f9eb2489611",
}


def usage():
    streams = {}
    for a in "session budget line match draft coach witness execute".split():
        z = list(map(json.loads, (ROOT / f"muse_{a}.jsonl").read_text().splitlines()))
        if (
            len(set(r["key"] for r in z)) != len(z)
            or len(z) != json.loads((ROOT / f"muse_{a}.json").read_text())["calls"]
        ):
            raise ValueError("log count mismatch")
        for r in z:
            b = r["body"]
            opt = b["options"]
            if (b["model"], r["digest"]) not in [t[:2] for t in MODELS.values()] or r[
                "runtime"
            ] != VERSION:
                raise ValueError("model identity")
            if (
                opt["temperature"] != 0
                or opt["seed"] != 1214001
                or opt["num_ctx"] != 4096
                or (r["tokens"][1] or 0) > opt["num_predict"]
            ):
                raise ValueError("budget")
        streams[a] = dict(
            calls=len(z),
            reasons=Counter(r["reason"] for r in z),
            observed_tokens=[sum(r["tokens"][j] or 0 for r in z) for j in [0, 1]],
            missing=sum(None in r["tokens"] for r in z),
        )
    return dict(calls=sum(a["calls"] for a in streams.values()), streams=streams)


def omits(rs):
    return [[v for j, v in enumerate(rs) if j % 8 != i] for i in range(8)]


def support(v):
    return (
        all(v[k] - v["personal"] >= 1 for k in ("solo", "fixed", "direct"))
        and v["nonadaptive"] > v["personal"]
    )


def carry(i):
    m, y = world("locked", i)
    return {p: [cost(m, y, p, b) for b in [True, False]] for p in POLICIES}


def closed(rs):
    means = {p: list(map(avg, zip(*(r[p] for r in rs)))) for p in POLICIES}

    def stats(k):
        ps = [r["plans"] for r in bundle() if r["model"] == k]
        v = {a: avg(means[r[a]][0] for r in ps) for a in ps[0]}
        v.update(
            direct=means["BV"][0], nonadaptive=avg(means[r["personal"]][1] for r in ps)
        )
        return v | dict(passed=support(v))

    return {k: stats(k) for k in MODELS}


def open_trial(i):
    m, y = world("extension", i)
    a, b = samples("extension", i, True)
    c, d = samples("extension", i, False)
    base = known(m + y)
    extra = [novel(m, y, op) for op in OPS]
    all_rules = sorted(set(base + sum(extra, [])))

    def loss(r):
        ids, avail, log = observe(m, y, r)
        j = pick(m, y, ids, avail, "B")
        pred = infer(all_rules, log | {j: r[j]}, base)
        return sum(x != t for x, t in zip(pred, r[8:])) / 3

    return dict(
        base=[u["normal/base"] for u in [a, b]],
        model=[u["normal/conflict"] for u in [a, b]],
        machine=[u["normal/conflict"] for u in [c, d]],
        always=[u["normal/always"] for u in [a, b]],
        full=[avg(map(loss, base)), avg(avg(map(loss, g)) for g in extra)],
    )


def extension(rs):
    v = {
        k: [round(100 * t, 6) for t in map(avg, zip(*(r[k] for r in rs)))]
        for k in rs[0]
    }
    scores = {a: round(mix(t, 0.25), 6) for a, t in v.items()}
    return dict(
        groups=v,
        loss=scores,
        passed=all(scores[a] - scores["model"] >= 0.5 for a in ("base", "full")),
    )


def run():
    for k, p in PINS.items():
        if sha256((ROOT / f"muse_{k}.json").read_bytes()).hexdigest() != p:
            raise ValueError("frozen result changed")
    if read("mix")["metrics"]["model"]["chosen"] != "normal/conflict":
        raise ValueError("policy drift")
    c = list(map(carry, range(512)))
    e = list(map(open_trial, range(96)))
    return dict(
        metrics=dict(closed=closed(c), extension=extension(e)),
        sensitivity=dict(
            closed=list(map(closed, omits(c))), extension=list(map(extension, omits(e)))
        ),
        usage=usage(),
        records=dict(closed=c, extension=e),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
