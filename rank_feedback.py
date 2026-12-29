"""A private consistency bit before executing a proposed experiment."""

import json
import sys
from example_direction import (
    ROOT as ROOT,
    render as prior,
    points,
    execute,
    table,
    replay,
)
from bind_action import rank

ARMS = ("check", "neutral", "swapped")


def match(g, note, first):
    return rank(g["scores"], g["after"].index(first)) == note


def inputs():
    raw = prior()
    if raw != (ROOT / "example_direction.json").read_text().strip():
        raise ValueError("prior replay changed")
    records = []
    for r in json.loads(raw)["rows"]:
        g = r["g"]
        first = r["picks"]["verbal"]
        note = r["notes"]["verbal"]
        records.append(dict(g=g, first=first, note=note, flag=match(g, note, first)))
    return records


def question(r, flag):
    g = r["g"]
    result = {None: "not checked", True: "matches", False: "does not match"}[flag]
    return "\n".join(
        [
            "Lab " + g["lab"] + ". Choose one probe for this experiment.",
            "Your saved score rank: " + r["note"],
            table(g["after"], g["scores"]),
            "Your proposed probe: " + r["first"],
            "Private check of proposed score rank against saved rank: " + result + ".",
            "Review your proposal. Keep or change it to follow your saved rank. Give only the final probe name.",
        ]
    )


def switched(first, second):
    return bool(first and second and first != second)


def stats(rows, a):
    v = [r["values"][a] for r in rows]
    return dict(
        accuracy=(2880 + sum(v)) / 7200,
        total=sum(v),
        missing=v.count(0),
        repairs=sum(
            x == 70 and r["values"]["first"] != 70 for r, x in zip(rows, v, strict=True)
        ),
        harms=sum(
            x != 70 and r["values"]["first"] == 70 for r, x in zip(rows, v, strict=True)
        ),
        middle=v.count(40),
        pairs=sum(x == y == 70 for x, y in zip(v[::2], v[1::2], strict=True)),
        changed=sum(switched(r["choices"][a], r["first"]) for r in rows),
        versus_check=sum(
            switched(r["choices"][a], r["choices"]["check"]) for r in rows
        ),
        blocks=[sum(v[:12]), sum(v[12:])],
    )


def accept(repairs, harms, pairs, gain, by):
    return repairs >= 8 and harms <= 2 and pairs >= 7 and gain >= 180 and min(by) > 0


def run(ask):
    rows = inputs()
    if (
        len(rows) != 24
        or any(
            r["note"] != r["g"]["d"] or r["flag"] == rows[i ^ 1]["flag"]
            for i, r in enumerate(rows)
        )
        or sum(points(r["g"], r["first"]) == 70 for r in rows) != 12
    ):
        return dict(summary=dict(passed=None, reason="unsupported history"))
    seen = set()
    for i, r in enumerate(rows):
        g = r["g"]
        flags = dict(check=r["flag"], neutral=None, swapped=rows[i ^ 1]["flag"])
        names = sorted(g["after"])
        ans = dict(
            first=r["first"],
            automatic=execute(g, r["note"]),
            middle=r["first"] if r["flag"] else execute(g, "middle"),
        )
        j = i % 3
        for a in ARMS[j:] + ARMS[:j]:
            p = question(r, flags[a])
            seen.add(p)
            x = ask(a, p, names)
            ans[a] = x if x in names else ""
        r.update(choices=ans, values={a: points(g, x) for a, x in ans.items()})
    s = {a: stats(rows, a) for a in rows[0]["values"]}
    q = s["check"]
    gain = q["total"] - max(s[a]["total"] for a in ("neutral", "swapped", "first"))
    by = [x - y for x, y in zip(q["blocks"], s["neutral"]["blocks"], strict=True)]
    missing = sum(s[a]["missing"] for a in ARMS)
    valid = sum(
        bool(r["choices"]["swapped"])
        and (r["choices"]["swapped"] != r["first"]) == r["flag"]
        for r in rows
    )
    good = (
        accept(q["repairs"], q["harms"], q["pairs"], gain, by) if missing <= 2 else None
    )
    return dict(
        summary=dict(
            passed=good,
            stats=s,
            distinct=len(seen),
            missing=missing,
            follow_wrong=valid,
            by=by,
        ),
        rows=rows,
    )


def render(live=False):
    return replay("rank_feedback", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
