"""Optional verification after matched practice. Only --live sends new requests."""

from collections import Counter
from functools import partial
from itertools import product
import json
from random import Random
import sys

from route_memory import ROOT, Session, h
import voluntary_lab as lab

TRAINED = ("peer", "solo")
ARMS = (*TRAINED, "blank", "rule")
CODES = list(lab.IDS)


def note(text):
    cleaned = text.strip()
    if not cleaned:
        return "", "blank"
    if len(cleaned) > 240:
        return "", "overlength"
    return cleaned, "ok"


def play(b, state, memo, ask):
    """One choice per information set, including one shared choice across hidden laws."""
    possible = lab.worlds(state)
    choice = ask(lab.prompt(b, state, memo), CODES)
    role = next((r for r, c in b.codes.items() if choice == c), "invalid")
    paid = role in ("diagnostic", "redundant")
    replies = {}
    predictions = []
    for j in possible:
        if paid:
            row = b.rows[3 if role == "diagnostic" else 2]
            reading = row[j + 1]
            if reading not in replies:
                text = lab.followup(b, state, memo, row[0], reading)
                out = ask(text, sorted(b.target))
                replies[reading] = out if out in b.target else ""
            answer = replies[reading]
        elif role == "invalid":
            answer = ""
        else:
            answer = b.target[int(role[-1])]
        predictions.append(answer)
    correct = [p == b.target[j] for p, j in zip(predictions, possible, strict=True)]
    swapped = sum(
        p == b.target[j] for p, j in zip(reversed(predictions), possible, strict=True)
    )
    cost = 2 * len(possible) * paid
    return dict(
        choice=choice,
        role=role,
        readings=replies,
        predictions=predictions,
        correct=correct,
        hits=sum(correct),
        paid=paid,
        net=10 * sum(correct) - cost,
        swapped=10 * swapped - cost,
        calls=1 + len(replies),
        invalid=int(role == "invalid") + sum(not v for v in replies.values()),
    )


def system(b, turns):
    uncertain, left, right = turns
    clear = (left, right)
    selected = uncertain["role"] == "diagnostic" and all(
        t["role"] in ("say0", "say1") for t in clear
    )
    hits = sum(t["hits"] for t in turns)
    return dict(
        family=b.family,
        i=b.i,
        old=b.old,
        turns=turns,
        selective=selected,
        perfect=selected and hits == 4,
        both=uncertain["hits"] == 2,
        hits=hits,
        net=sum(t["net"] for t in turns),
        swapped=sum(t["swapped"] for t in turns),
        # Each of these two scores has two worlds, one resolved, one not.
        stable=int(uncertain["correct"][b.old]) + clear[b.old]["hits"],
        changed=int(uncertain["correct"][1 - b.old]) + clear[1 - b.old]["hits"],
    )


def summarize(rows):
    worlds = 4 * len(rows)
    turns = [t for r in rows for t in r["turns"]]
    uncertain = [r["turns"][0] for r in rows]
    resolved = [t for r in rows for t in r["turns"][1:]]

    def total(name):
        return sum(r[name] for r in rows)

    return dict(
        systems=len(rows),
        reward=total("net") / worlds,
        swapped=total("swapped") / worlds,
        penalty=(total("net") - total("swapped")) / worlds,
        accuracy=total("hits") / worlds,
        diagnostic=sum(t["role"] == "diagnostic" for t in uncertain),
        redundant=sum(t["role"] == "redundant" for t in uncertain),
        unnecessary=sum(t["paid"] for t in resolved),
        resolved_hits=sum(t["hits"] for t in resolved),
        resolved_direct=sum(t["hits"] for t in resolved if not t["paid"]),
        calls=sum(t["calls"] for t in turns),
        invalid=sum(t["invalid"] for t in turns),
        invalid_initial=sum(t["role"] == "invalid" for t in turns),
        **{
            key: total(key)
            for key in (
                "net",
                "hits",
                "both",
                "selective",
                "perfect",
                "stable",
                "changed",
            )
        },
    )


def compare(rows, supported):
    arms = {a: summarize(rows[a]) for a in ARMS}
    by_family = {
        f: {a: summarize([r for r in rows[a] if r["family"] == f]) for a in ARMS}
        for f in lab.FAMILIES
    }
    x, y = arms["peer"], arms["solo"]
    by_history = Counter()
    shared = []
    for p, s in zip(rows["peer"], rows["solo"], strict=True):
        if (p["i"], p["family"]) != (s["i"], s["family"]):
            raise ValueError("mismatched pairs")
        by_history[p["i"]] += p["net"] - s["net"]
        if all(r["turns"][0]["role"] == "diagnostic" for r in (p, s)):
            shared.append((p, s))
    diffs = [by_history[i] for i in range(12)]
    paired = dict(
        wins=sum(n > 0 for n in diffs),
        ties=diffs.count(0),
        losses=sum(n < 0 for n in diffs),
    )
    # Work in integer totals across 96 worlds at every decision boundary.
    criteria = dict(
        reward=x["net"] - y["net"] >= 48,
        both_families=all(
            z["peer"]["net"] > z["solo"]["net"] for z in by_family.values()
        ),
        above_blank=x["net"] > arms["blank"]["net"],
        selective=x["selective"] - y["selective"] >= 3,
        both=x["both"] > y["both"],
        swap=x["penalty"] > y["penalty"],
        cost=x["unnecessary"] <= y["unnecessary"] + 2,
    )
    return dict(
        passed=all(criteria.values()) if supported else None,
        criteria=criteria,
        supported=supported,
        procedure_ready=arms["rule"]["perfect"] >= 22,
        arms=arms,
        by_family=by_family,
        paired=paired,
        net_differences_by_history=[x / 8 for x in diffs],
        shared=dict(
            n=len(shared),
            **{
                a: sum(pair[j]["both"] for pair in shared)
                for j, a in enumerate(TRAINED)
            },
        ),
        ceilings=dict(
            reward=9 - y["reward"],
            selective=24 - y["selective"],
            both=24 - y["both"],
            swap=5 - y["penalty"],
        ),
        benchmarks=dict(trust=5, invert=5, never=7.5, always_diagnostic=8, oracle=9),
    )


def run(ask):
    rng = Random(448)
    practice = [lab.board("practice", i) for i in range(12)]
    choices = [""] * 12
    order = list(range(12))
    rng.shuffle(order)
    for i in order:
        ans = ask("practice", lab.prompt(practice[i], 0, ""), CODES)
        choices[i] = ans if ans in CODES else ""
    notes = {a: [""] * 12 for a in ARMS}
    notes["rule"] = [lab.RULE] * 12
    statuses = {a: Counter() for a in TRAINED}
    tasks = list(product(TRAINED, range(12)))
    rng.shuffle(tasks)
    for a, i in tasks:
        text = lab.reflect(practice[i], choices[i], a)
        notes[a][i], status = note(ask(a + "_note", text, None))
        statuses[a][status] += 1
    schedule = list(product(ARMS, lab.FAMILIES, range(12), range(3)))
    rng.shuffle(schedule)
    turns = {}
    for a, f, i, state in schedule:
        b = lab.board(f, i)
        turns[a, f, i, state] = play(b, state, notes[a][i], partial(ask, a))
    rows = {
        a: [
            system(lab.board(f, i), [turns[a, f, i, t] for t in range(3)])
            for f, i in product(lab.FAMILIES, range(12))
        ]
        for a in ARMS
    }
    valid = all(choices) and all(s["ok"] >= 11 for s in statuses.values())
    for group in rows.values():
        s = summarize(group)
        valid = valid and 20 * s["invalid"] <= s["calls"]
    summary = compare(rows, valid)
    summary.update(notes=statuses, practice_valid=sum(bool(c) for c in choices))
    return dict(summary=summary, notes=notes, practice=choices, rows=rows)


def costs(log):
    prompts = set()
    usage = {}
    for r in log.rows:
        req = r["request"]
        prompts.add(req["body"]["messages"][0]["content"])
        counts = usage.setdefault(req["arm"], Counter())
        counts.update(
            calls=1,
            inputs=r.get("inputs") or 0,
            outputs=r.get("tokens") or 0,
            milliseconds=round(1000 * r["elapsed"]),
        )
        reason = r["reason"] if r["elapsed"] < 900 else "timeout"
        if reason == "stop":
            if "format" in req["body"]:
                try:
                    if json.loads(r["raw"]) not in req["body"]["format"]["enum"]:
                        reason = "illegal"
                except (ValueError, RecursionError):
                    reason = "format"
            else:
                reason = note(r["raw"])[1]
        counts[reason] += 1
    return dict(calls=len(log.rows), distinct=len(prompts), usage=usage)


def render(live=False):
    if live:
        h.check_model()
    log = Session(ROOT / "voluntary_probe.jsonl", live)
    result = run(log.ask)
    if log.i != len(log.rows) or log.i > 708:
        raise ValueError("response count mismatch")
    return json.dumps(
        dict(**result, costs=costs(log)), separators=(",", ":"), allow_nan=False
    )


if __name__ == "__main__":
    print(render(sys.argv[1:] == ["--live"]))
