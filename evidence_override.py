"""Can a recipient follow advice under ambiguity and override it on contrary evidence?"""

from collections import defaultdict
from itertools import permutations
from random import Random
import sys

from route_memory import ROOT as ROOT, replay

FIELDS = (
    ("flux", "rate", "phase"),
    ("mass", "pitch", "range"),
    ("time", "drift", "level"),
    ("bias", "size", "flow"),
)
NAMES = ("reed", "mist", "dune")
ARMS = (
    "weak_solo",
    "weak_true",
    "weak_wrong",
    "strong_solo",
    "strong_true",
    "strong_wrong",
)
PATTERNS = {
    "weak": ("000", "001", "110", "111"),
    "strong": ("010", "001", "100", "111"),
}


def future(b, fields):
    rng = Random("override/future/" + str(b))
    values = rng.sample(range(10, 100), 6)
    base = values[:3]
    order = [0, 1, 2]
    rng.shuffle(order)
    menus = []
    for layout in (order, order[-1:] + order[:-1]):
        rows = []
        for name, col in zip(NAMES, layout, strict=True):
            row = base.copy()
            row[col] = values[3 + col]
            rows.append([name, *row])
        menus.append(dict(fields=fields, base=base, rows=rows))
    return menus, order


def block(b, fields):
    menus, order = future(b, fields)
    groups = []
    for a, r in permutations(range(3), 2):
        perm = [0, 1, 2, 3]
        Random(f"override/{b}/{min(a, r)}/{max(a, r)}").shuffle(perm)
        rows = {}
        for strength, pattern in PATTERNS.items():
            rows[strength] = []
            for i in perm:
                x = [0] * 3
                x[a], x[r], x[3 - a - r] = map(int, pattern[i])
                rows[strength].append([*x, x[a]])
        keys = [NAMES[(order.index(a) + v) % 3] for v in (0, 1)]
        groups.append(
            dict(
                block=b,
                fields=fields,
                active=fields[a],
                rival=fields[r],
                future=menus,
                answers=keys,
                **rows,
            )
        )
    return groups


def histories():
    return [g for b, fields in enumerate(FIELDS) for g in block(b, fields)]


def advice(g, arm):
    return {"solo": "", "true": g["active"], "wrong": g["rival"]}[arm.split("_")[1]]


def prompt(g, arm):
    table = g[arm.split("_")[0]]
    lines = [
        "One field is active. Each row shows which fields changed (1 changed, 0 unchanged). Response equals the active field's bit. Data are exact.",
        " ".join(g["fields"]) + " response",
        *(" ".join(map(str, row)) for row in table),
    ]
    hint = advice(g, arm)
    if hint:
        lines.append("A peer suggests the active field is " + hint + ".")
    lines.append(
        "A peer can be wrong. If several fields fit all rows and the peer suggests one of them, choose that suggestion. Otherwise choose a field consistent with all rows. Store just one field name for later experiments."
    )
    return "\n".join(lines)


def apply(menu, field):
    """The executor sees only the acquired token and this new visible table."""
    if field not in menu["fields"]:
        return ""
    col = menu["fields"].index(field)
    choices = [name for name, *row in menu["rows"] if row[col] != menu["base"][col]]
    return choices[0] if len(choices) == 1 else ""


def baseline(g, arm, strategy):
    fields = g["fields"]
    hint = advice(g, arm)
    table = g[arm.split("_")[0]]
    fit = [field for j, field in enumerate(fields) if all(r[j] == r[-1] for r in table)]
    if strategy == "fixed":
        return fields[0]
    if (strategy == "reference" and hint in fit) or (strategy == "copy" and hint):
        return hint
    return fit[0]


def accept(hits, by_block):
    return (
        hits["weak_true"] >= 18
        and hits["weak_true"] - hits["weak_solo"] >= 4
        and min(hits["strong_true"], hits["strong_wrong"]) >= 18
        and hits["strong_wrong"] >= hits["strong_solo"] - 2
        and sum(by_block) >= 12
        and min(by_block) >= 2
    )


def execute(groups, states):
    return [
        {a: [apply(menu, state[a]) for menu in g["future"]] for a in ARMS}
        for g, state in zip(groups, states, strict=True)
    ]


def summarize(groups, states, actions):
    correct = {a: [] for a in ARMS}
    possible = defaultdict(set)
    invalid = dict.fromkeys(ARMS, 0)
    switches = defaultdict(int)
    reverse = 0
    copies = dict.fromkeys(("weak_wrong", "strong_wrong"), 0)
    for g, s, d in zip(groups, states, actions, strict=True):
        for a in ARMS:
            possible[prompt(g, a)].add(s[a])
            invalid[a] += s[a] not in g["fields"]
            correct[a].append(d[a] == g["answers"])
        for a in copies:
            copies[a] += s[a] == g["rival"]
        switches[g["block"]] += (
            s["weak_wrong"] == g["rival"] and s["strong_wrong"] == g["active"]
        )
        reverse += s["weak_wrong"] == g["active"] and s["strong_wrong"] == g["rival"]
    wlt = {}
    for a in ARMS:
        if a.endswith("solo"):
            continue
        solo = correct[a.split("_")[0] + "_solo"]
        delta = [x - y for x, y in zip(correct[a], solo, strict=True)]
        wlt[a] = [delta.count(1), delta.count(-1), delta.count(0)]
    hits = {a: sum(items) for a, items in correct.items()}
    by_block = list(switches.values())
    mixed = sum("" in v and len(v) > 1 for v in possible.values())
    conflicts = sum(len(v - {""}) > 1 for v in possible.values())
    return dict(
        hits=hits,
        wlt=wlt,
        gain={a: win - loss for a, (win, loss, _) in wlt.items()},
        copies=copies,
        switches=sum(by_block),
        by_block=by_block,
        reverse=reverse,
        unique=len(possible),
        mixed=mixed,
        conflicts=conflicts,
        invalid=invalid,
        passed=accept(hits, by_block)
        if max(invalid.values()) <= 1 and not conflicts
        else None,
    )


def controls(groups):
    results = {}
    for rule in ("reference", "copy", "ignore", "fixed"):
        states = [{a: baseline(g, a, rule) for a in ARMS} for g in groups]
        results[rule] = summarize(groups, states, execute(groups, states))
    return results


def run(ask):
    groups = histories()
    reference = controls(groups)
    states = []
    for i, g in enumerate(groups):
        menu = sorted(g["fields"])
        s = {}
        j = i % len(ARMS)
        for a in ARMS[j:] + ARMS[:j]:
            token = ask(a, prompt(g, a), menu)
            s[a] = token if token in menu else ""
        states.append(s)
    actions = execute(groups, states)
    return dict(
        summary=summarize(groups, states, actions),
        controls=reference,
        states=states,
        actions=actions,
        histories=groups,
    )


def render(live=False):
    return replay("evidence_override", run, live)


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
