"""Issue 362. Only --live may append to the local Muse record."""

from dataclasses import dataclass
from itertools import permutations, product
import json
from random import Random
from statistics import mean
import sys

from after_worlds import plans, score
from decision_lab import Lab
from study_quality import counts

LAYOUTS = tuple(product((1, -1), repeat=3))
ORDERS = tuple(permutations(range(3)))
RULE = (
    "Try every first test. For each result separately, choose the remaining test "
    "maximizing the sum over its outcomes of the larger target weight total. "
    "Choose the first test with greatest combined score across both branches."
)


@dataclass
class Board:
    rows: list
    columns: tuple
    codes: tuple
    menu: tuple

    def prompt(self, note, first=None, bit=None):
        names = "LMN"
        header = " ".join(names[k] for k in self.columns)
        table = "\n".join(
            " ".join(str(bits[k]) for k in self.columns) + f" {target} {weight}"
            for bits, target, weight in self.rows
        )
        options = ", ".join(
            f"{names[k]}={self.codes[k]}" for k in self.menu if k != first
        )
        task = "Choose the first test."
        if first is not None:
            observed = (
                "result hidden, decide in advance" if bit is None else f"result {bit}"
            )
            task = f"First test {names[first]}, {observed}. Choose a different second test."
        return f"""Private strategy: {note}
One machine is drawn with probability proportional to weight. Read two different tests. You can adapt the second choice to the first result. Maximize expected target accuracy. The predictor uses weighted majority among matching rows.
{header} target weight
{table}
{task} Options: {options}. Return only the two-bit code of your choice."""

    def choose(self, ask, note, first=None, bit=None):
        raw = ask(self.prompt(note, first, bit), 2)
        if raw in self.codes:
            choice = self.codes.index(raw)
            if choice != first:
                return choice
        return None


def board(split, i, family, layout, *, roles=None):
    # Hidden roles are permuted separately from the table and the response menu.
    rng = Random(f"362/{split}/{family}/{i}")
    if roles is None:
        roles = (
            ORDERS[(i + 2 * family) % 6] if split == "unseen" else rng.choice(ORDERS)
        )
    mask = [rng.randrange(2) for _ in roles]
    rows = []
    # Order: two possible paths, only one determines failure. Interaction:
    # a noisy parity reading tells whether the first two voters disagree.
    weights = (61 + i // 6, 39 - i // 6) if split == "unseen" else (63 + i, 37 - i)
    for flag, x, z in product(range(2), repeat=3):
        y = int(x + (flag ^ x) + z >= 2) if family else (x, z)[flag]
        for error, mass in enumerate((9, 1) if family else (1,)):
            bits = (flag ^ error, x, z)
            rows.append(
                (tuple(bits[k] ^ mask[k] for k in roles), y, weights[flag] * mass)
            )
    rng.shuffle(rows)
    columns, labels, menu = layout
    return Board(
        rows, (0, 1, 2)[::columns], ("00", "01", "10")[::labels], (0, 1, 2)[::menu]
    )


def check_board(b, ask):
    best = max(plans(), key=lambda p: score(b.rows, p))
    first = b.choose(ask, RULE)
    moves = [first]
    if first == best[0]:
        moves.extend(b.choose(ask, RULE, first, bit) for bit in (0, 1))
    return dict(key=best, actions=moves, passed=tuple(moves) == best)


def execution(ask):
    boards = []
    failed = 0
    for i in range(10):
        trials = []
        for layout in LAYOUTS:
            trial = check_board(board("execute", i, i % 2, layout), ask)
            trials.append(dict(layout=layout, **trial))
            if not trial["passed"]:
                failed += 1
                break
        boards.append(trials)
        if failed == 2:
            break
    full = len(boards) - failed
    return dict(
        passed=full >= 9,
        full=full,
        maximum_full=10 - failed,
        failed=failed,
        unattempted=10 - len(boards),
        boards=boards,
    )


def execute_rule(prompt, n):
    """Check the supplied procedure from visible text, without board metadata."""
    lines = prompt.splitlines()
    if n != 2 or len(lines) < 5 or lines[0] != "Private strategy: " + RULE:
        raise ValueError("expected the instructed task")
    names = lines[2].split()[:3]
    data = []
    for line in lines[3:-1]:
        *values, y, w = map(int, line.split())
        data.append((dict(zip(names, values, strict=True)), y, w))
    task, menu = lines[-1].split(" Options: ")
    options = dict(x.split("=") for x in menu.split(".")[0].split(", "))

    def correct(rows, test):
        return sum(
            max(
                sum(w for bits, y, w in rows if bits[test] == v and y == pred)
                for pred in (0, 1)
            )
            for v in (0, 1)
        )

    def adaptive(first):
        return sum(
            max(
                correct([r for r in data if r[0][first] == v], second)
                for second in names
                if second != first
            )
            for v in (0, 1)
        )

    if task.startswith("Choose the first"):
        choice = max(options, key=adaptive)
    else:
        first, info = task.removeprefix("First test ").split(", ", 1)

        def follow(second):
            return sum(
                correct([r for r in data if r[0][first] == v], second)
                for v in (0, 1)
                if info.startswith(("result hidden", f"result {v}."))
            )

        choice = max(options, key=follow)
    return options[choice]


def verify_display():
    """Implementation check only. No learner data, no unobserved-board fill."""
    return [
        sum(
            check_board(board("execute", i, i % 2, layout), execute_rule)["passed"]
            for layout in LAYOUTS
        )
        for i in range(10)
    ]


def run(lab):
    gate = execution(lab.ask)
    out = dict(execution=gate, stage3="unmeasured")
    if gate["passed"]:
        out["next"] = "task gate"
    else:
        out["next"] = "suspend stage 3; verified machine execution"
    out["display_check_layouts_per_board"] = verify_display()
    out["quality"] = lab.finish()
    with lab.path.open() as f:
        rows = list(map(json.loads, f))
    if any(row["tokens"] is None for row in rows):
        out["quality"]["tokens"] = None
    out["missing"] = counts("lab_stage3", rows)
    out["invalid_actions"] = sum(
        a is None
        for group in gate["boards"]
        for trial in group
        for a in trial["actions"]
    )
    # Branch choices are requested only when the first choice was correct.
    actions = {
        "first": dict(requests=0, correct=0),
        "second": dict(requests=0, correct=0),
    }
    for group in gate["boards"]:
        for trial in group:
            for step, choice in enumerate(trial["actions"]):
                stats = actions["first" if step == 0 else "second"]
                stats["requests"] += 1
                stats["correct"] += choice == trial["key"][step]
    out["actions"] = actions
    out["seconds"] = round(sum(r["elapsed"] for r in rows), 3)
    return out


def report(live):
    initial = run(Lab("stage3", False, True))
    recovery = run(Lab("stage3_recovery", live, True))
    return dict(recovery=recovery, initial=initial)


def delegation_board(i, family):
    return board(
        "delegate362", i, family, LAYOUTS[0 if i < 6 else 7], roles=ORDERS[i % 6]
    )


def paired_choice(b, ask):
    """Both paths share the displayed-text executor after the first choice."""
    selected = b.choose(ask, RULE)
    root = b.choose(execute_rule, RULE)

    def tree(first):
        return (first, *(b.choose(execute_rule, RULE, first, v) for v in (0, 1)))

    mechanical = tree(root)
    hybrid = tree(selected) if selected is not None else None
    values = {t: score(b.rows, t) for t in plans()}
    # Only the independent audit below can inspect enumerated scores.
    if values[mechanical] != max(values.values()):
        raise ValueError("machine did not optimize the displayed problem")
    if hybrid and values[hybrid] != max(
        v for t, v in values.items() if t[0] == selected
    ):
        raise ValueError("nonoptimal second choice")
    return dict(
        machine_plan=mechanical,
        hybrid_plan=hybrid,
        machine=values[mechanical],
        hybrid=values[hybrid] if hybrid else None,
        fixed=max(v for t, v in values.items() if t[1] == t[2]),
        swapped=values[root, mechanical[2], mechanical[1]],
    )


def compare_execution(ask):
    families = {"order": [], "vote": []}
    for i in range(12):
        for family, records in enumerate(families.values()):
            records.append(paired_choice(delegation_board(i, family), ask))
    summaries = {}
    valid = True
    for name, records in families.items():
        averages = {
            key: mean(row[key] for row in records)
            for key in ("machine", "fixed", "swapped")
        }
        missing = sum(r["hybrid"] is None for r in records)
        hybrid = None if missing else mean(r["hybrid"] for r in records)
        gain = None if missing else round(100 * (averages["machine"] - hybrid), 8)
        valid &= (
            not missing
            and round(averages["machine"] - averages["fixed"], 8) >= 0.05
            and round(averages["machine"] - averages["swapped"], 8) >= 0.03
        )
        summaries[name] = dict(
            **averages,
            hybrid=hybrid,
            gain_pp=gain,
            missing=missing,
            same_first=sum(
                r["hybrid_plan"] is not None
                and r["machine_plan"][0] == r["hybrid_plan"][0]
                for r in records
            ),
        )
    decision = "inconclusive"
    if valid:
        decision = (
            "validate_full"
            if all(f["gain_pp"] >= 3 for f in summaries.values())
            else "below_margin"
        )
    return dict(decision=decision, families=summaries, records=families)


def ask_with_recovery(original, retry, prompt, n):
    """Replay every transport failure. Stop before another live retry on OOM."""
    answer = original.ask(prompt, n)
    row = original.last
    while row["reason"] == "http_500" and not row["raw"]:
        answer = retry.ask(prompt, n)
        row = retry.last
        if retry.fresh and row["reason"] == "http_500":
            raise RuntimeError("retry failed; wait for free memory, then resume")
    return answer


def study(live):
    past = report(False)
    if past["recovery"]["execution"]["passed"]:
        raise ValueError("fallback requires a failed gate")
    lab = Lab("stage3_delegate", live, True)
    retry = Lab("stage3_delegate_retry", live, True)
    diagnostic = compare_execution(lambda p, n: ask_with_recovery(lab, retry, p, n))
    quality = lab.finish()
    retry_quality = retry.finish()
    rows = []
    for session in (lab, retry):
        if session.i:
            with session.path.open() as f:
                rows.extend(map(json.loads, f))
    diagnostic.update(
        initial_requests=quality,
        transport_retries=retry_quality,
        known_tokens=sum(row["tokens"] or 0 for row in rows),
        unknown_token_costs=sum(row["tokens"] is None for row in rows),
        missing=counts("lab_stage3_delegate", rows),
        seconds=round(sum(r["elapsed"] for r in rows), 3),
    )
    provenance = {}
    for name, key in (("aborted_gate", "initial"), ("recovered_gate", "recovery")):
        run_info = past[key]
        provenance[name] = dict(
            log="lab_stage3" if key == "initial" else "lab_stage3_recovery",
            http_errors=run_info["missing"].get("http_error", 0),
            valid_actions=run_info["quality"]["calls"] - run_info["invalid_actions"],
            invalid_actions=run_info["invalid_actions"],
            used_in_mechanical_fallback=False,
        )
    invalid = sum(f["missing"] for f in diagnostic["families"].values())
    provenance["mechanical_fallback"] = dict(
        logs=[lab.path.stem, retry.path.stem],
        http_errors=diagnostic["missing"].get("http_error", 0),
        valid_actions=lab.i - invalid,
        invalid_actions=invalid,
        retry_for_request=[
            row["request"]["i"] + 1
            for row in rows[: lab.i]
            if row["reason"] == "http_500" and not row["raw"]
        ],
    )
    return dict(provenance=provenance, mechanical_fallback=diagnostic, **past)


if __name__ == "__main__":
    print(json.dumps(study("--live" in sys.argv), indent=2))
