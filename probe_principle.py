"""Probe selection with renamed instruments after withdrawal of marked examples."""

from random import Random
import re
import sys
from route_memory import clean, replay, ROOT as ROOT

BLOCKS = (
    "heat load speed",
    "tone span gain",
    "depth width height",
    "delay angle force",
)
PRACTICE = ["fox", "ant", "bee"]
FRESH = ("elm oak ash", "pond lake bay", "sun moon star")
LEARN = ("solo", "peer", "misleading")
ARMS = (*LEARN, "oracle", "field")


def histories():
    data = []
    for b, block in enumerate(BLOCKS):
        rng = Random("principle/menu/" + str(b))
        values = rng.sample(range(10, 100), 36)
        layouts = []
        for phase in range(2):
            p = [0, 1, 2]
            rng.shuffle(p)
            layouts.append(p)
        for active in range(3):
            train, test = [], []
            for phase, p in enumerate(layouts):
                for j in range(3):
                    ix = 18 * phase + 6 * j
                    base = values[ix : ix + 3]
                    cols = p[j:] + p[:j]
                    rows = [
                        [*base[:c], values[ix + 3 + c], *base[c + 1 :]] for c in cols
                    ]
                    z = dict(
                        base=base,
                        rows=rows,
                        target=cols.index(active),
                        names=FRESH[j].split() if phase else PRACTICE,
                    )
                    if phase:
                        test.append(
                            [
                                z,
                                z
                                | dict(
                                    rows=rows[-1:] + rows[:-1],
                                    target=(z["target"] + 1) % 3,
                                ),
                            ]
                        )
                    else:
                        train.append(z)
            data.append(
                dict(fields=block.split(), active=active, train=train, test=test)
            )
    return data


def display(g, z, observed=False):
    lines = ["probe " + " ".join(g["fields"]), "base " + " ".join(map(str, z["base"]))]
    for j, (name, row) in enumerate(zip(z["names"], z["rows"], strict=True)):
        suffix = f" response={int(j == z['target'])}" if observed else ""
        lines.append(name + " " + " ".join(map(str, row)) + suffix)
    return "\n".join(lines)


def practice(g, a):
    lines = [
        "One field is active. In each solved trial a probe responds only when that field differs from base. Learn how to select the responsive probe when names and settings change."
    ]
    for z in g["train"]:
        lines.append(display(g, z, True))
        if a != "solo":
            c = (g["active"] + int(a == "misleading")) % 3
            name = next(
                n
                for n, r in zip(z["names"], z["rows"], strict=True)
                if r[c] != z["base"][c]
            )
            lines.append("Peer marked: " + name)
    lines.append(
        "Write a private note for future trials naming the active field and how to choose. Use no numbers or probe names. At most 240 characters. Only the note."
    )
    return "\n".join(lines)


def prompt(g, z, note):
    return (
        "Your own note: "
        + note
        + "\n"
        + display(g, z)
        + "\nChoose the probe that would respond under the active mechanism, distinguishing it from no response. Return only its name."
    )


def check_display(text):
    """Check sufficiency of a logged privileged prompt, without history or target."""
    note, header, baseline, *rows, _ = text.splitlines()
    field = (
        note.removeprefix("Your own note: ")
        .removeprefix("Select the probe changing ")
        .removesuffix(" from base.")
    )
    labels = header.split()
    if field not in labels[1:]:
        return ""
    column = labels.index(field)
    value = baseline.split()[column]
    names = [r.split()[0] for r in rows if r.split()[column] != value]
    return names[0] if len(names) == 1 else ""


def read_literal(text):
    """Offline only. Can an exact field-name reader recover an executable choice?"""
    note, header, *rest = text.rsplit("\n", 6)
    note = note.removeprefix("Your own note: ")
    words = set(re.findall(r"\w+", note.casefold()))
    fields = words.intersection(header.split()[1:])
    if len(fields) != 1:
        return ""
    return check_display("\n".join(["Your own note: " + fields.pop(), header, *rest]))


def cross_check(groups, notes):
    out = {}
    for a in ARMS:
        abstain = pairs = 0
        for g, n in zip(groups, notes, strict=True):
            answers = [
                read_literal(prompt(g, z, n[a])) for pair in g["test"] for z in pair
            ]
            abstain += answers.count("")
            pairs += score(g, answers)["pairs"]
        out[a] = dict(abstain=abstain, pairs=pairs)
    return out


def retain(text):
    return "" if re.search(r"\b(fox|ant|bee)\b", text, re.I) else clean(text)


def score(g, answers):
    expected = [z["names"][z["target"]] for pair in g["test"] for z in pair]
    ok = [a == y for a, y in zip(answers, expected, strict=True)]
    return dict(pairs=sum(ok[i] and ok[i + 1] for i in range(0, 6, 2)), hits=sum(ok))


def accept(n, s, m, gains):
    return n >= 18 and min(n - s, n - m) >= 5 and sum(x > 0 for x in gains) >= 3


def annotate(g, ask, i):
    notes = {}
    t = i % 3
    for a in LEARN[t:] + LEARN[:t]:
        notes[a] = retain(ask(a, practice(g, a), None))
    field = g["fields"][g["active"]]
    return notes | dict(
        oracle=f"Select the probe changing {field} from base.", field=field
    )


def sole(g, note):
    return [
        j for j, f in enumerate(g["fields"]) if re.search(r"\b" + f + r"\b", note, re.I)
    ] == [g["active"]]


def run(ask):
    groups = histories()
    notes = [annotate(g, ask, i) for i, g in enumerate(groups)]
    decisions = []
    misses = {a: 0 for a in ARMS}
    for i, g in enumerate(groups):
        acts = {a: [] for a in ARMS}
        for j, pair in enumerate(g["test"]):
            for v, z in enumerate(pair):
                rot = (i + j + v) % 5
                for a in ARMS[rot:] + ARMS[:rot]:
                    choice = ask(a, prompt(g, z, notes[i][a]), sorted(z["names"]))
                    misses[a] += choice not in z["names"]
                    acts[a].append(choice)
        decisions.append(acts)
    rows = [
        {a: score(g, d[a]) for a in ARMS}
        for g, d in zip(groups, decisions, strict=True)
    ]
    by_block = [
        {a: sum(r[a]["pairs"] for r in rows[i : i + 3]) for a in ARMS}
        for i in (0, 3, 6, 9)
    ]
    totals = {}
    missing = 0
    for a in ARMS:
        lost = sum(not n[a] for n in notes)
        missing += lost
        hits = sum(r[a]["hits"] for r in rows)
        mentioned = sum(sole(g, n[a]) for g, n in zip(groups, notes, strict=True))
        totals[a] = dict(
            hits=hits,
            pairs=sum(r[a]["pairs"] for r in rows),
            accuracy=0.5 * (72 - misses[a]) / 72 + 0.5 * hits / 72,
            bad_notes=lost,
            bad_actions=misses[a],
            sole_active=mentioned,
        )
    passed = accept(
        *(totals[a]["pairs"] for a in ("peer", "solo", "misleading")),
        [b["peer"] - b["solo"] for b in by_block],
    )
    wlt = {}
    for a in ("solo", "misleading"):
        ds = [r["peer"]["pairs"] - r[a]["pairs"] for r in rows]
        wlt[a] = [sum(d > 0 for d in ds), sum(d < 0 for d in ds), ds.count(0)]
    invalid = sum(misses.values())
    return dict(
        summary=dict(
            passed=passed if missing <= 1 and invalid <= 18 else None,
            bad_actions=invalid,
            bad_notes=missing,
            **totals,
            blocks=by_block,
            wlt=wlt,
        ),
        literal_check=cross_check(groups, notes),
        histories=groups,
        notes=notes,
        actions=decisions,
        scores=rows,
    )


def render(live=False):
    return replay("probe_principle", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
