import json
from collections import Counter
import re
from hashlib import sha256
from muse_menus import ROOT
from muse_session import MODELS, VERSION
from retest_invent import read
from retest_select import panel, cards, report, aggregate
from retest_ambiguity import group

PINS = {
    "invent": "0fe95ae06e629dae9b3f82a44060ead74a922f4c606b93faf22ea411f71e9250",
    "rival": "9f3f2dcf9e1f77ddad715db6c6c4065ca7f9ddc38a135863d0ef6dfd0f7db46d",
    "roles": "187ce638dc2c5a74d22cf3a35989354d5dfd14d743e9ced8abe6bbb264d085a2",
    "rotate": "452c9e3051dc3666e8c6bf0bcfabf8749a8ced6b8dd9903f2044330efa644017",
    "protect": "3e828a23ca01fa8412b003105dbc88cb60f84993f8d918a18cc324d0080411b8",
    "select": "c635ea975e1d0c4773bfb2d3bc184b5df11c074723ec698e53c120a104554b9f",
}


def check(k, pin):
    if sha256((ROOT / f"retest_{k}.json").read_bytes()).hexdigest() != pin:
        raise ValueError(k)


def usage():
    out = {}
    for k in ["invent", "rival", "roles", "rotate"]:
        rows = list(
            map(json.loads, (ROOT / f"retest_{k}.jsonl").read_text().splitlines())
        )
        model = "muse" if k in ("invent", "rival") else "gemma"
        if (
            len(rows) != len(set(r["key"] for r in rows))
            or len(rows) != json.loads((ROOT / f"retest_{k}.json").read_text())["calls"]
        ):
            raise ValueError("count")
        for r in rows:
            if (r["body"]["model"], r["digest"]) != MODELS[model][:2] or r[
                "runtime"
            ] != VERSION:
                raise ValueError("identity")
        out[k] = dict(
            model=model,
            n=len(rows),
            reasons=Counter(r["reason"] for r in rows),
            tokens=[sum(r["tokens"][j] or 0 for r in rows) for j in [0, 1]],
        )
    return dict(calls=sum(v["n"] for v in out.values()), streams=out)


def cluster(i):
    return i % 32 // 16 * 8 + i % 8


CONTROLS = ("self", "prior", "decoder")


def gaps(g):
    return {a: round(g[a][2] - g["tester"][2], 7) for a in CONTROLS}


def gates(z):
    g = z["all"]
    return {a: v >= 0.0025 for a, v in gaps(g).items()} | dict(
        known=round(g["tester"][0] - g["old"][0], 7) <= 0.01,
        replicate=all(gaps(z[s])["self"] > 0 for s in ["first", "second"]),
    )


def audit(rows):
    omits = [
        gaps(aggregate([v for j, v in enumerate(rows) if cluster(j) != i]))
        for i in range(16)
    ]
    diffs = [gaps(v) for v in rows]
    return {
        a: dict(
            win=sum(v[a] > 0 for v in diffs),
            tie=sum(v[a] == 0 for v in diffs),
            loss=sum(v[a] < 0 for v in diffs),
            omit=[f(v[a] for v in omits) for f in [min, max]],
        )
        for a in CONTROLS
    }


def direct(line):
    data = {int(a, 2): b for a, b in re.findall(r"([01]{2})=([01])", line)}
    m = re.search(r"Tester: the missing output was ([01])\.$", line)
    if len(data) != 3 or not m:
        raise ValueError("incomplete field note")
    return "".join(data.get(j, m[1]) for j in range(4))


def from_logs():
    out = []
    for k in ["roles", "rotate"]:
        rows = [
            json.loads(s) for s in (ROOT / f"retest_{k}.jsonl").read_text().splitlines()
        ]
        for i in range(2):
            r = next(v for v in rows if v["key"] == f"{k}/tester/{i}")
            lines = r["body"]["messages"][0]["content"].splitlines()[1:-1]
            if len(lines) != 8:
                raise ValueError("device count")
            for line in lines:
                out.append(cards()[len(out)] | {"decoder": [direct(line)]})
    if out != cards():
        raise ValueError("field note mismatch")
    return out


def run():
    for k, pin in PINS.items():
        check(k, pin)
    if read("select")["control"] != "prior":
        raise ValueError("selection")
    values = from_logs()
    rows = [panel("retest-locked", i, values[i % 32]) for i in range(128)]
    z = report(rows)
    both = [
        r for i, r in enumerate(rows) if cards()[i % 32]["decoder"][0] in group("both")
    ]
    stress = [panel("retest-stress", i, t, 0.2, 0.7) for i, t in enumerate(values)]
    return dict(
        gates=gates(z),
        gaps=gaps(z["all"]),
        columns="known composite mixed",
        usage=usage(),
        metrics=z,
        audit=audit(rows),
        both=dict(n=len(both), metrics=aggregate(both)),
        stress=aggregate(stress),
        records=rows,
        stress_records=stress,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
