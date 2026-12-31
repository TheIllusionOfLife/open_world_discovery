"""Can generic measurement valuation correct repeated mistakes? Offline by default."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random

import band_transfer as b
from brief_exchange import Session, context
from forecast_table import (
    PROCEDURE as PROCEDURE,
    code as code,
    design,
    layouts,
    panels,
    prompt,
    view,
)

LOG = Path("evidence/prediction_value.jsonl")


def summarize(stage, boards, choices):
    counts = Counter()
    flags = []
    per_board = []
    possible_hits = 0
    for i, p in enumerate(boards):
        correct = []
        entries = []
        for r in (0, 1):
            row = []
            codes = []
            for k in layouts(stage):
                j = choices[i, r, k]
                possible_hits += p.size
                counts["n"] += 1
                ok = None if j is None else j == p.best(r)
                row.append(ok)
                codes.append("-" if j is None else str(j))
                if ok is None:
                    continue
                counts["valid"] += 1
                counts["right"] += int(ok)
                counts["attainable"] += p.scores(r)[j]
                counts[
                    f"balanced_winner_{r}"
                    if p.best(r) == p.balanced(r)
                    else f"skew_winner_{r}"
                ] += 1
                if not ok:
                    error = "balanced" if j == p.balanced(r) else "skew"
                    counts[f"error_{error}_{r}"] += 1
            entries.append("".join(codes))
            correct.append(row)
            if all(z is False for z in row):
                counts["repeated_errors"] += 1
            if "-" not in entries[-1] and len(set(entries[-1])) == 1:
                counts["stable"] += 1
        flags.append(correct)
        per_board.append(entries)
    result = {
        name: counts[name]
        for name in ("n", "valid", "right", "attainable", "stable", "repeated_errors")
    }
    result.update(
        decisions=per_board,
        laws=possible_hits,
        attainable_rate=counts["attainable"] / possible_hits,
        perfect=[i for i, board in enumerate(flags) if all(map(all, board))],
        by_reading={
            name: counts[name] for name in sorted(counts) if name.endswith(("_0", "_1"))
        },
    )
    return result, flags


def repaired(alone, aided, optimistic=False):
    fixed = {}
    for i, (a, best) in enumerate(zip(alone, aided, strict=True)):
        if not all(
            z is True or (optimistic and z is None) for row in best for z in row
        ):
            continue
        readings = [
            r
            for r, row in enumerate(a)
            if all(z is False or (optimistic and z is None) for z in row)
        ]
        if readings:
            fixed[i] = readings
    return fixed


def qualifies(fixed):
    return len(fixed) >= 4 and {r for group in fixed.values() for r in group} == {0, 1}


def gate(stage, ask):
    boards = panels(stage)
    control = "solo" if stage == "screen" else "id"
    choices = {control: {}, "procedure": {}}
    plan = [
        (i, r, k, a)
        for i in range(len(boards))
        for r in (0, 1)
        for k in layouts(stage)
        for a in choices
    ]
    Random(f"45501/order/{stage}").shuffle(plan)
    for i, r, k, a in plan:
        p = boards[i]
        w = view(p, r, k)
        result = ask(f"{stage}/{a}/{i}/{r}/{k}", prompt(p, r, k, a), w.labels)
        choices[a][i, r, k] = w.columns[w.labels.index(result)] if result else None
    arms = {}
    labels = {}
    for a, d in choices.items():
        arms[a], labels[a] = summarize(stage, boards, d)
    answer = dict(
        arms=arms,
        boards=[
            dict(
                size=p.size,
                switch=p.switch,
                scores=[p.scores(r) for r in (0, 1)],
                balanced=[p.balanced(r) for r in (0, 1)],
            )
            for p in boards
        ],
    )
    if stage == "screen":
        alone, aided = labels["solo"], labels["procedure"]
        fixes = repaired(alone, aided)
        possible = repaired(alone, aided, True)
        valid = all(z["n"] == z["valid"] for z in arms.values())
        improved = worse = unchanged = 0
        for key, j in choices["solo"].items():
            other = choices["procedure"][key]
            if j is None or other is None:
                continue
            i, r, _ = key
            if j == other:
                unchanged += 1
            elif j == boards[i].best(r):
                worse += 1
            else:
                improved += 1
        max_perfect = sum(all(False not in row for row in board) for board in aided)
        max_gain = (
            arms["procedure"]["right"]
            + 48
            - arms["procedure"]["valid"]
            - arms["solo"]["right"]
        )
        passed = (
            valid
            and len(arms["procedure"]["perfect"]) >= 11
            and qualifies(fixes)
            and improved > worse
        )
        feasible = max_perfect >= 11 and qualifies(possible) and max_gain > 0
        answer.update(
            repairs=fixes,
            possible=possible,
            harmed=repaired(aided, alone),
            better=improved,
            worse=worse,
            unchanged=unchanged,
            possible_perfect=max_perfect,
            possible_gain=max_gain,
        )
    else:
        passed = all(
            len(z["perfect"]) >= 9 and z["valid"] * 10 >= 9 * z["n"]
            for z in arms.values()
        )
        feasible = all(
            sum(all(False not in row for row in board) for board in flags) >= 9
            for flags in labels.values()
        )
    answer["pass"] = passed
    answer["outcome"] = (
        "positive" if passed else "inconclusive" if feasible else "negative"
    )
    return answer


def alignment(boards, decisions):
    """Reuse choices for the other first reading in the same device and layout."""
    out = {t: dict(n=0, actual=0, swapped=0) for t in ("stay", "switch")}
    for board, pair in zip(boards, decisions, strict=True):
        totals = out["switch" if board["switch"] else "stay"]
        for r, (x, y) in enumerate(board["scores"]):
            correct = str(int(y > x))
            totals["n"] += len(pair[r])
            totals["actual"] += pair[r].count(correct)
            totals["swapped"] += pair[1 - r].count(correct)
    return out


def diagnostic(screen):
    """Post hoc denominator audit. Does not alter either registered gate."""
    arms = screen["arms"]
    solo = arms["solo"]
    eligible = []
    boards = screen["boards"]
    for i, board in enumerate(boards):
        for r, (x, y) in enumerate(board["scores"]):
            wrong = str(int(x > y))
            if solo["decisions"][i][r] == wrong * len(layouts("screen")):
                eligible.append(i)
                break
    count = len(screen["repairs"])
    return dict(
        reading_alignment={
            k: alignment(boards, z["decisions"]) for k, z in arms.items()
        },
        eligible=eligible,
        repair_given_error=count / len(eligible) if eligible else None,
        repaired_over_all=count / len(boards),
        best_possible_gain=solo["n"] - solo["right"],
        perfect_by_switch={
            arm: [
                sum(boards[i]["switch"] == flip for i in a["perfect"])
                for flip in (False, True)
            ]
            for arm, a in arms.items()
        },
    )


def decision(result):
    """Reconcile each frozen condition with the calls actually issued."""
    screen = result["screen"]
    arms = screen["arms"]
    tests = dict(
        perfect=len(arms["procedure"]["perfect"]) >= 11,
        repaired=len(screen["repairs"]) >= 4,
        coverage={r for rs in screen["repairs"].values() for r in rs} == {0, 1},
        complete=all(a["valid"] == a["n"] for a in arms.values()),
        gain=arms["procedure"]["right"] > arms["solo"]["right"],
    )
    eligible = all(tests.values())
    execution = result.get("execution")
    if eligible != screen["pass"] or eligible != (execution is not None):
        raise ValueError("execution inconsistent with the development decision")
    if not tests["complete"]:
        reason = "invalid development response"
    elif not result["diagnostic"]["eligible"]:
        reason = "no recurrent unaided errors"
    elif not eligible:
        reason = "development thresholds missed"
    else:
        reason = "development thresholds met"
    return dict(
        screen_tests=tests,
        reason=reason,
        screen_calls=sum(z["n"] for z in arms.values()),
        execution_eligible=eligible,
        execution_calls=0
        if execution is None
        else sum(z["n"] for z in execution["arms"].values()),
        execution_result=None if execution is None else execution["outcome"],
    )


def study(ask):
    structure = {
        str(n): design([p for p in panels("design") if p.size == n]) for n in (8, 10)
    }
    if not all(d["pass"] for d in structure.values()):
        raise ValueError("design not qualified")
    result = {"design": structure}
    for stage in ("screen", "execution"):
        result[stage] = gate(stage, ask)
        result["outcome"] = result[stage]["outcome"]
        if not result[stage]["pass"]:
            break
    result["diagnostic"] = diagnostic(result["screen"])
    result["decision"] = decision(result)
    return result


def check_context(rows):
    for row in rows:
        observed = row.get("observed")
        samples = row.get("samples")
        after = row.get("after")
        if (
            not isinstance(observed, list)
            or any(type(n) is not int or n <= 0 for n in observed)
            or observed != sorted(set(observed))
            or type(samples) is not int
            or samples < len(observed)
            or bool(samples) != bool(observed)
            or "after" not in row
            or (after is not None and (type(after) is not int or after <= 0))
            or "context" not in row
            or row["context"] != context(observed, after)
        ):
            raise ValueError("inconsistent context evidence")


def render(path=LOG, live=False):
    log = Session(path, live)
    previous = len(log.rows)
    check_context(log.rows)
    result = study(log.ask)
    if log.i != len(log.rows) or log.i != (416 if result["screen"]["pass"] else 96):
        raise ValueError("unexpected number of calls")
    check_context(log.rows[previous:])
    result["costs"] = b.costs(log.rows)
    result["during_only"] = sum(
        z["after"] is None and z["context"] == 8192 for z in log.rows
    )
    return json.dumps(result, indent=2, sort_keys=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    print(render(live=parser.parse_args().live))
