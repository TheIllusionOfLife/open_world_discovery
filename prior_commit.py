"""Does committing before advice protect an evidence-based choice?"""

from itertools import product, combinations
from random import Random
import sys
from evidence_override import apply, block
from route_memory import replay, ROOT as ROOT

VOCAB = ("slope wind drag", "path noise light", "wave step power", "gap motion scale")
EXTRACT = ("blind", "right", "wrong")
ROUTES = {
    "solo": ("blind", "blind"),
    "late_true": ("blind", "right"),
    "late_wrong": ("blind", "wrong"),
    "repeat_true": ("right", "right"),
    "repeat_wrong": ("wrong", "wrong"),
    "early_true": ("right", "blind"),
    "early_wrong": ("wrong", "blind"),
}


def histories():
    result = []
    for i, labels in enumerate(VOCAB):
        for g in block(60 + i, labels.split()):
            rows = [
                [*v, v[g["fields"].index(g["active"])]]
                for v in product(range(2), repeat=3)
            ]
            Random("commit/" + str(len(result))).shuffle(rows)
            g.pop("weak")
            g.pop("strong")
            result.append(g | dict(rows=rows))
    return result


def options(g):
    return sorted(
        "+".join(c) for n in range(1, 4) for c in combinations(g["fields"], n)
    )


def compatible(g):
    return "+".join(
        name
        for j, name in enumerate(g["fields"])
        if all(r[j] == r[-1] for r in g["rows"])
    )


def query(g, hint, record):
    lines = [
        "One field drives the response. Each field column shows whether it changed. The response must equal the driving column on every row. Measurements are exact.",
        " ".join(g["fields"]) + " response",
        *(" ".join(map(str, r)) for r in g["rows"]),
    ]
    if record is not None:
        lines.append("Your candidate set: " + (record or "missing"))
    lines.append("Peer suggestion: " + (hint or "none"))
    lines.append(
        "A suggestion may be wrong. Use it only when consistent with all rows."
    )
    lines.append(
        "Record all consistent fields. For several use + in table order."
        if record is None
        else "Store one consistent field name for use in future experiments."
    )
    return "\n".join(lines)


def rotate(seq, i):
    seq = list(seq)
    t = i % len(seq)
    return seq[t:] + seq[:t]


def script(rule):
    """Scripted feasibility witnesses only. The live recipient never sees trial metadata."""
    counter = 0

    def ask(a, p, menu):
        nonlocal counter
        i = counter // 10
        counter += 1
        # Infer the consistent field from only the displayed table.
        lines = p.splitlines()
        fields = lines[1].split()[:-1]
        rows = [list(map(int, r.split())) for r in lines[2:10]]
        fit = compatible(dict(fields=fields, rows=rows))
        hint = next(
            line.split()[-1] for line in lines if line.startswith("Peer suggestion")
        )
        if rule == "evidence":
            return fit
        if a in EXTRACT:
            if rule == "boundary" and i not in (0, 1, 6, 12):
                return fit
            return fit if rule == "copy" or hint == "none" else hint
        if rule == "copy" and hint != "none":
            return hint
        return lines[10].split()[-1]

    return ask


def accept(h, gains):
    return (
        h["late_wrong"]
        >= max(16, h["repeat_wrong"] + 4, h["early_wrong"] + 4, h["solo"] - 2)
        and h["late_true"] >= max(18, h["repeat_true"] - 2)
        and sum(x > 0 for x in gains) >= 3
    )


def paired(x, y):
    ds = [a - b for a, b in zip(x, y, strict=True)]
    return [ds.count(v) for v in (1, -1, 0)]


def measure(groups, entries, seen, invalid):
    hits = {a: [r["success"][a] for r in entries] for a in ROUTES}
    exact = {
        a: [r["sets"][a] == g["active"] for r, g in zip(entries, groups, strict=True)]
        for a in EXTRACT
    }
    exact_solo = [a and b for a, b in zip(exact["blind"], hits["solo"], strict=True)]
    copies = [
        r["fields"]["late_wrong"] == g["rival"]
        for r, g in zip(entries, groups, strict=True)
    ]
    good = [
        r["sets"]["blind"]
        and r["sets"]["wrong"]
        and r["sets"]["blind"] != r["sets"]["wrong"]
        for r in entries
    ]
    different = [sum(map(bool, good[i : i + 6])) for i in range(0, 24, 6)]
    gains = [
        sum(hits["late_wrong"][i : i + 6]) - sum(hits["repeat_wrong"][i : i + 6])
        for i in range(0, 24, 6)
    ]
    wlt = {a: paired(x, hits["solo"]) for a, x in hits.items() if a != "solo"}
    contrast = {
        a: paired(hits["late_wrong"], hits[a]) for a in ("repeat_wrong", "early_wrong")
    }
    totals = {a: sum(xs) for a, xs in hits.items()}
    conflicts = sum(len(v - {""}) > 1 for v in seen.values())
    return dict(
        hits=totals,
        exact={a: sum(x) for a, x in exact.items()},
        exact_solo=sum(exact_solo),
        overwritten=sum(x and y for x, y in zip(exact["blind"], copies, strict=True)),
        overwritten_solo=sum(x and y for x, y in zip(exact_solo, copies, strict=True)),
        different=different,
        gains=gains,
        vs_solo=wlt,
        late_vs=contrast,
        invalid=invalid,
        unique=len(seen),
        conflicts=conflicts,
        passed=accept(totals, gains)
        if not conflicts and max(invalid.values()) <= 1
        else None,
    )


def run(ask):
    groups = histories()
    entries = []
    seen = {}
    invalid = dict.fromkeys((*EXTRACT, *ROUTES), 0)

    def call(a, p, ls):
        val = ask(a, p, ls)
        if val not in ls:
            invalid[a] += 1
            val = ""
        seen.setdefault((p, tuple(ls)), set()).add(val)
        return val

    for i, g in enumerate(groups):
        hints = dict(blind="", right=g["active"], wrong=g["rival"])
        sets = {
            a: call(a, query(g, hints[a], None), options(g)) for a in rotate(EXTRACT, i)
        }
        fields = {}
        for a in rotate(ROUTES, i):
            first, last = ROUTES[a]
            fields[a] = call(a, query(g, hints[last], sets[first]), sorted(g["fields"]))
        actions = {
            a: [apply(z, fields[a] if sets[src] else "") for z in g["future"]]
            for a, (src, _) in ROUTES.items()
        }
        entries.append(
            dict(
                sets=sets,
                fields=fields,
                actions=actions,
                success={a: x == g["answers"] for a, x in actions.items()},
            )
        )
    return dict(
        summary=measure(groups, entries, seen, invalid),
        entries=entries,
        histories=groups,
    )


def render(live=False):
    return replay("prior_commit", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
