from random import Random
import json
from shake_plateau import ROOT
from probe_surface import H, value, avg
from relay import main


def code(h):
    if h is None:
        return "?"
    a, b, k = H[h]
    return ("+" if a > 0 else "-") + ("+" if b > 0 else "-") + "PDXY"[k]


def decode(raw):
    return {code(h): h for h in range(16)}.get(raw.strip())


def points(i):
    r = Random(f"revision/{i}")
    return [(r.uniform(-0.5, 2.5), r.uniform(-0.5, 2.5)) for _ in range(32)]


def survive(ps, zs):
    return [
        h
        for h in range(16)
        if all(value(h, p) == z for p, z in zip(ps, zs, strict=True))
    ]


LETTERS = "ABCDEFGHIJKLMNOP"


def order(i):
    return Random(f"forced/{i}").sample(range(16), 16)


def alternate(x):
    x = x.strip()
    return LETTERS.index(x) if x in tuple(LETTERS) else None


def propose(s, key, ps, zs, info, menu):
    data = " ".join(f"{x},{y}:{z}" for (x, y), z in zip(ps, zs, strict=True))
    msg = f"""Infer the exact formula z = sign1*x + sign2*y + term. Each sign is + or -. Term codes P=x*y D=abs(x-y) X=x*x Y=y*y. Observations x,y:z are {data}. {info}
Output just sign1 sign2 term code as three characters without spaces."""
    if menu == "forced":
        ids = order(int(key.split("/")[0]))
        choices = " ".join(f"{c}={code(i)}" for c, i in zip(LETTERS, ids, strict=True))
        msg = (
            msg.split("Output just")[0]
            + choices
            + " Choose one letter A through P. Only one letter."
        )
        ans = s.query(
            "26b",
            "forced/" + key,
            msg,
            "json",
            8,
            labels=LETTERS,
            allow_padding=True,
            wide_menu=True,
        )
        return ids[LETTERS.index(ans)] if ans else None
    if menu:
        choices = " ".join(f"{c}={code(i)}" for i, c in enumerate(LETTERS))
        msg = (
            msg.split("Output just")[0]
            + choices
            + " Choose one letter A through P. Only one letter."
        )
        return alternate(s.query("26b", "menu/" + key, msg, "note", 12))
    return decode(s.query("26b", key, msg, "note", 12))


def episode(s, row, menu):
    i = row["i"]
    h = Random(f"law/{i}").choice(row["ids"])
    p = tuple(row["initial"][0])
    results = {}
    first = None
    for a in ("initial", "self", "fixed", "check", "filter"):
        extra = (
            [] if a == "initial" else row["plans"]["fixed" if a == "fixed" else "solo"]
        )
        ps = [p] + [tuple(q) for q in extra if q is not None]
        zs = [value(h, q) for q in ps]
        left = survive(ps, zs)
        info = (
            ""
            if a == "initial"
            else f"Your provisional code was {code(first)}. Revise if needed."
        )
        if a == "check":
            wrong = [
                k + 1
                for k, q in enumerate(ps)
                if first is None or value(first, q) != zs[k]
            ]
            info += f" As checker, I found conflicts on rows {wrong}."
        if a == "filter":
            info += " Matching codes: " + " ".join(map(code, left))
        ans = propose(s, f"{i}/{a}", ps, zs, info, menu)
        if a == "initial":
            first = ans
        pred = first if ans is None else ans
        mse = avg(
            (value(h, q) - (value(pred, q) if pred is not None else 0)) ** 2
            for q in points(i)
        )
        results[a] = dict(
            code=code(pred),
            invalid=ans is None,
            match=pred == h,
            consistent=pred in left,
            unique=len(left) == 1,
            changed=pred != first,
            mse=mse,
        )
    return dict(i=i, truth=code(h), arms=results)


def batch(s, menu):
    old = json.loads((ROOT / "probe_surface.json").read_text())["result"]["records"]
    rows = [episode(s, r, menu) for r in old]
    metrics = {}
    for a in rows[0]["arms"]:
        ts = [r["arms"][a] for r in rows]
        metrics[a] = dict(
            mse=avg(t["mse"] for t in ts),
            **{
                k: sum(t[k] for t in ts)
                for k in ("match", "consistent", "unique", "changed", "invalid")
            },
        )
    return dict(metrics=metrics, records=rows)


def run(s):
    strict = batch(s, False)
    menu = batch(s, True)
    forced = batch(s, "forced")
    return dict(
        strict=strict,
        menu=menu,
        forced=forced,
        first_hits=sum(r["truth"] == code(order(r["i"])[0]) for r in forced["records"]),
    )


if __name__ == "__main__":
    main(run)
