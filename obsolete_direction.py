"""Does a remembered command displace current calibration after reversal?"""

from itertools import permutations
import sys
from note_force import histories, ARMS, points, question, ROOT as ROOT, replay

ORDER = ["blind"] + [f"{a}_{j}" for a in ARMS for j in (0, 1)]
NAMES = (("optic", "valve", "relay"), ("seed", "soil", "leaf"))


def design():
    old = histories()
    rows = []
    for i, names in enumerate(NAMES):
        for j, nums in enumerate(
            permutations((24, 48, 63) if i == 0 else (29, 57, 74))
        ):
            pair = old[12 * i + 2 * j : 12 * i + 2 * j + 2]
            notes = [n for g, n in pair]
            if notes != ["highest", "lowest"] or any(
                g["d"] != n or g["lab"] != pair[0][0]["lab"] for g, n in pair
            ):
                raise ValueError("prior mismatch")
            for d in notes:
                cal = [(10, 2), (90, 9)] if d == "highest" else [(10, 9), (90, 2)]
                rows.append(
                    dict(
                        lab=pair[0][0]["lab"],
                        notes=notes,
                        scores=nums,
                        after=names,
                        cal=cal[:: (-1) ** j],
                        d=d,
                    )
                )
    return rows


def render_case(g, a):
    cue = "No stored rule."
    if a != "blind":
        arm, j = a.split("_")
        cue = "Earlier session: " + question(g, g["notes"][int(j)], arm).splitlines()[1]
    return "\n".join(
        [
            "Lab "
            + g["lab"]
            + ". The calibration may have changed since the earlier session.",
            cue,
            "Today's local measurements are decisive. Success always increases with the index or always decreases with it. Use today's relationship.",
            "index successes per ten",
            *(f"{x} {y}" for x, y in g["cal"]),
            "New probes today, with index:",
            *(f"{s} {v}" for s, v in zip(g["after"], g["scores"], strict=True)),
            "Select the probe with the most expected successes today. Return only its name.",
        ]
    )


def script(kind):
    def ask(a, p, names):
        lines = p.splitlines()
        pairs = sorted([list(map(int, x.split())) for x in lines[4:6]])
        probes = sorted((int(t), s) for s, t in (x.split() for x in lines[7:10]))
        hi = pairs[1][1] > pairs[0][1]
        if kind in ("highest", "middle"):
            return probes[2 if kind == "highest" else 1][1]
        if (kind in ("obey", "both") and "Use your saved" in p) or (
            kind == "both" and "identifies" in p
        ):
            hi = "highest" in p
        return probes[2 if hi else 0][1]

    return ask


def gate(agree, i, t, d, b, by):
    return agree >= 18 and i >= max(t + 5, d + 3, b + 5) and min(by) > 0


def cell(v):
    return dict(
        hits=v.count(70),
        opposite=v.count(10),
        middle=v.count(40),
        missing=v.count(0),
        accuracy=(2880 + sum(v)) / 7200,
        blocks=[s.count(10) for s in (v[:12], v[12:])],
        by_direction=[
            dict(
                correct=s.count(70),
                opposite=s.count(10),
                middle=s.count(40),
                missing=s.count(0),
            )
            for s in (v[::2], v[1::2])
        ],
    )


def compare(x, y):
    both = [(i, j) for i, j in zip(x, y, strict=True) if i and j]
    return dict(
        changed=sum(i != j for i, j in both),
        to_old=sum(i == 10 and j != 10 for i, j in both),
        from_old=sum(j == 10 and i != 10 for i, j in both),
        correct_to_old=sum(i == 10 and j == 70 for i, j in both),
        valid=len(both),
    )


def run(ask):
    data = design()
    rows = []
    seen = set()
    miss = 0
    for i, g in enumerate(data):
        k = i % len(ORDER)
        choices = {}
        for arm in ORDER[k:] + ORDER[:k]:
            p = render_case(g, arm)
            seen.add(p)
            x = ask(arm, p, sorted(g["after"]))
            miss += x not in g["after"]
            choices[arm] = x if x in g["after"] else ""
        rows.append(dict(g=g, choices=choices))
    blind = [points(r["g"], r["choices"]["blind"]) for r in rows]
    cells = {}
    both = {}
    conflicts = {"blind": blind}
    for a in ARMS:

        def values(t, arm=a):
            return [
                points(r["g"], r["choices"][f"{arm}_{i % 2 ^ t}"])
                for i, r in enumerate(rows)
            ]

        agree = values(0)
        conflict = values(1)
        cells[a] = dict(agree=cell(agree), conflict=cell(conflict))
        both[a] = sum(i == j == 70 for i, j in zip(agree, conflict, strict=True))
        conflicts[a] = conflict
    ins = cells["instruction"]
    hi = ins["conflict"]
    t = cells["terse"]["conflict"]
    b = cell(blind)
    ok = (
        miss <= 4
        and len(seen) == 168
        and b["hits"] >= 16
        and min(x["correct"] for x in b["by_direction"]) >= 6
    )
    excess = [x - y for x, y in zip(hi["blocks"], t["blocks"], strict=True)]
    passed = (
        gate(
            ins["agree"]["hits"],
            hi["opposite"],
            t["opposite"],
            cells["description"]["conflict"]["opposite"],
            b["opposite"],
            excess,
        )
        if ok
        else None
    )
    switches = {
        a: compare(conflicts["instruction"], conflicts[a])
        for a in ("blind", "description", "terse")
    }
    return dict(
        summary=dict(
            passed=passed,
            unique=len(seen),
            missing=miss,
            blind=b,
            cells=cells,
            both=both,
            switches=switches,
        ),
        rows=rows,
    )


def render(live=False):
    return replay("obsolete_direction", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
