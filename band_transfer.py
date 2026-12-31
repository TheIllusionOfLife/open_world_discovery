"""Rebuild the predeclared band transfer study. No inference unless --live is set."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
import re
from statistics import mean

from band_lab import (
    CHECK as CHECK,
    chart,
    design,
    flash,
    layouts,
    menu,
    panels,
    practice,
    procedure,
    prompt,
    revision,
    target,
    CODES,
    READINGS,
)
import gemma_horizon as h
from muse_session import MODELS, VERSION, request as muse_request

PORT = 11434
MODEL, DIGEST, _ = MODELS["muse"]
LOG = Path("evidence/band_transfer.jsonl")
RESULT = LOG.with_suffix(".json")
ARMS = ("A", "B", "C", "blank")
WORLDS = ("QUIET", "ACTIVE")


def request(key, text, options):
    body = muse_request("muse", text, 4096, options)
    body["options"].update(num_ctx=8192, temperature=1, top_p=0.95, top_k=64)
    stage, arm, *_ = key.split("/")
    return dict(
        key=key,
        arm=arm,
        stage=stage,
        body=body,
        digest=DIGEST,
        runtime=VERSION,
        limit=900,
    )


def parse(text, options):
    if options is None:
        return text.strip() if len(text.strip()) <= 240 else ""
    try:
        ans = json.loads(text)
    except (ValueError, RecursionError):
        return ""
    return ans if isinstance(ans, str) and ans in list(options) else ""


def reason(row):
    if row["elapsed"] >= 900:
        return "timeout"
    if row["reason"] != "stop":
        return row["reason"]
    if row.get("context") is None:
        return "runtime"
    menu = row["request"]["body"].get("format", {}).get("enum")
    if not row["raw"].strip():
        return "empty"
    if not parse(row["raw"], menu):
        return "overlong" if menu is None else "invalid"
    return "ok"


class Session(h.Record):
    def _record_attempt(self, row):
        # Record the final reply before reporting a missing residency snapshot.
        try:
            row["context"] = next(
                (
                    z["context_length"]
                    for z in h.api(PORT, "ps")["models"]
                    if z["digest"] == DIGEST
                ),
                None,
            )
        finally:
            super()._record_attempt(row)

    def ask(self, key, text, options):
        req = request(key, text, options)
        if self.i == len(self.rows):
            if not self.live:
                raise ValueError("missing response: " + key)
            if h.api(PORT, "version")["version"] != VERSION or not any(
                m["name"] == MODEL
                and m["digest"] == DIGEST
                and not m.get("remote_host")
                for m in h.api(PORT, "tags")["models"]
            ):
                raise ValueError("local Muse pin mismatch")
            self.send(req, port=PORT)
        row = self.rows[self.i]
        if row["request"] != req:
            raise ValueError("request drift at " + key)
        if row["reason"] in ("stop", "length") and row.get("context") not in (
            None,
            8192,
        ):
            raise ValueError("context mismatch at " + key)
        self.i += 1
        return parse(row["raw"], options) if reason(row) == "ok" else ""


def costs(rows):
    result = {}
    for stage, arm in sorted(
        {(z["request"]["stage"], z["request"]["arm"]) for z in rows}
    ):
        items = [
            z
            for z in rows
            if z["request"]["arm"] == arm and z["request"]["stage"] == stage
        ]
        result[stage + "/" + arm] = dict(
            n=len(items),
            valid=sum(reason(z) == "ok" for z in items),
            status=Counter(map(reason, items)),
            seconds=round(sum(z["elapsed"] for z in items), 3),
            input=sum(z.get("inputs") or 0 for z in items),
            max_input=max(z.get("inputs") or 0 for z in items),
            tokens=sum(z.get("tokens") or 0 for z in items),
            max_tokens=max(z.get("tokens") or 0 for z in items),
            missing_usage=sum(
                None in (z.get("tokens"), z.get("inputs")) for z in items
            ),
        )
    return result


def possible_repairs(solo, procedure_boards):
    """Post hoc upper bound only. Never qualifies an arm or changes missingness."""
    possible = {}
    for i, (alone, aided) in enumerate(zip(solo, procedure_boards, strict=True)):
        if any(False in branch for branch in aided):
            continue
        branches = [r for r, branch in enumerate(alone) if True not in branch]
        if branches:
            possible[i] = branches
    return possible


def gate(step, xs, ask):
    screen = step == "screen"
    arms = ["solo", "procedure"] if screen else ["id", "procedure"]
    decisions = {}
    schedule = [
        (x, r, k, a)
        for x in xs
        for r in range(2)
        for k in layouts(step, x)
        for a in arms
    ]
    Random("4501/" + step).shuffle(schedule)
    for x, r, k, arm in schedule:
        answer = target(x, r, k)
        note = {"solo": "", "procedure": procedure(x), "id": f"Choose site {answer}."}[
            arm
        ]
        key = f"{step}/{arm}/{x.i}/{r}/{k}"
        returned = ask(key, prompt(x, r, k, note), menu(k))
        decisions[arm, x.i, r, k] = None if not returned else returned == answer

    summary = {}
    for arm in arms:
        boards = [
            [[decisions[arm, x.i, r, k] for k in layouts(step, x)] for r in range(2)]
            for x in xs
        ]
        flat = [z for board in boards for row in board for z in row]
        perfect = [i for i, board in enumerate(boards) if all(map(all, board))]
        summary[arm] = dict(
            perfect=perfect,
            boards=boards,
            correct=flat.count(True),
            valid=len(flat) - flat.count(None),
            n=len(flat),
        )
    if screen:
        repaired = {
            i: [
                r
                for r in range(2)
                if all(z is False for z in summary["solo"]["boards"][i][r])
            ]
            for i in summary["procedure"]["perfect"]
        }
        repaired = {i: rs for i, rs in repaired.items() if rs}
        passed = (
            len(summary["procedure"]["perfect"]) >= 11
            and len(repaired) >= 4
            and {r for rs in repaired.values() for r in rs} == {0, 1}
            and all(z["valid"] == z["n"] for z in summary.values())
        )
        summary.update(corrected=len(repaired), repaired=repaired)
        summary["optimistic_bound"] = possible_repairs(
            summary["solo"]["boards"], summary["procedure"]["boards"]
        )
    else:
        passed = all(
            len(z["perfect"]) >= 9 and z["valid"] >= 0.9 * z["n"]
            for z in summary.values()
        )
    summary["pass"] = passed
    return summary


def forecast(x, r, site, lamp, note):
    raw = x.sites[2 * r + (CODES.index(site) ^ (x.layout & 1))]
    return (
        chart(x) + f"\nFirst observation: {READINGS[r]}. You tested site {site}. "
        f"If ACTIVE, these bands change there: [{' '.join(raw)}]. If QUIET none change. "
        f"The two states had equal prior probability. The lamp read {lamp}.\n"
        f"Field note: {note or '(none)'}\nPredict the true disturbance state. Answer only ACTIVE or QUIET."
    )


def evaluate(x, arm, note, ask):
    suffix = f"{arm}/{x.i}/{x.family}"
    choices = [
        ask(f"choice/{suffix}/{r}", prompt(x, r, x.layout, note), menu(x.layout))
        for r in range(2)
    ]
    correct = sum(site == target(x, r, x.layout) for r, site in enumerate(choices))
    invalid = choices.count("")
    cache = {}
    scores = []
    for swap in [0, 1]:
        score = 0
        for r in range(2):
            site = choices[r ^ swap]
            if not site:
                continue
            for world in WORLDS:
                raw = x.sites[2 * r + (CODES.index(site) ^ (x.layout & 1))]
                lamp = "FLASH" if world == "ACTIVE" and flash(x.pair, raw) else "DARK"
                key = f"forecast/{suffix}/{r}/{site}/{lamp}"
                if key not in cache:
                    cache[key] = ask(key, forecast(x, r, site, lamp, note), WORLDS)
                score += cache[key] == world
        scores.append(score)
    return dict(
        i=x.i,
        family=x.family,
        flip=x.flip,
        choices=choices,
        useful=correct,
        invalid=invalid,
        wasted=2 - invalid - correct,
        correct=scores[0],
        swap=scores[1],
        forecasts=len(cache),
        missing=list(cache.values()).count(""),
    )


def total(rows):
    ans = {
        key: sum(row[key] for row in rows)
        for key in (
            "correct",
            "swap",
            "useful",
            "wasted",
            "invalid",
            "forecasts",
            "missing",
        )
    }
    for f in (0, 1):
        ans[f"family{f}"] = sum(t["correct"] for t in rows if t["family"] == f)
    ans.update(
        reversal=sum(t["flip"] and t["useful"] == 2 for t in rows),
        stable=sum(not t["flip"] and t["useful"] == 2 for t in rows),
        accuracy=ans["correct"] / 96,
    )
    return ans


def contrasts(rows):
    rng = Random(4502)
    gaps = {}
    for a, c in ("BA", "CA", "CB"):
        gaps[a + c] = [
            sum(s["correct"] for s in rows[a] if s["i"] == i)
            - sum(s["correct"] for s in rows[c] if s["i"] == i)
            for i in range(12)
        ]
    samples = {ac: [] for ac in gaps}
    for _ in range(20000):
        ids = rng.choices(range(12), k=12)
        for ac, ds in gaps.items():
            samples[ac].append(sum(ds[i] for i in ids) / 96)
    out = {}
    for ac, values in samples.items():
        values.sort()
        k = int(0.025 / 3 * len(values))
        ds = gaps[ac]
        out[ac] = dict(
            history=ds,
            rate=mean(ds) / 8,
            wins=sum(v > 0 for v in ds),
            ties=ds.count(0),
            losses=sum(v < 0 for v in ds),
            interval=[values[k], values[-k - 1]],
        )
    return out


def advantages(a, b):
    return dict(
        both=all(b[k] > a[k] for k in ("family0", "family1")),
        swap=b["correct"] - a["correct"] > b["swap"] - a["swap"],
    )


def pilot(xs, ask):
    notes = {arm: [] for arm in ARMS}
    rows = {arm: [] for arm in ARMS}
    rng = Random("4501/histories")
    for x in xs[::2]:
        scripts = practice(x)
        for arm in rng.sample(ARMS, len(ARMS)):
            revisions = []
            if arm != "blank":
                old = ""
                for t, p in enumerate(scripts):
                    old = ask(f"revise/{arm}/{x.i}/{t}", revision(p, arm, old), None)
                    revisions.append(old)
            final = revisions[-1] if revisions else ""
            mentioned = sorted(set(re.findall(r"\b[A-H]\b", final)))
            notes[arm].append(
                dict(
                    text=revisions,
                    isolated_letters=mentioned,
                    pair_match=mentioned == list(x.pair),
                )
            )
    for x in rng.sample(xs, len(xs)):
        for arm in rng.sample(ARMS, len(ARMS)):
            note = notes[arm][x.i]["text"]
            rows[arm].append(evaluate(x, arm, note[-1] if note else "", ask))
    totals = {arm: total(items) for arm, items in rows.items()}
    for arm, z in totals.items():
        z.update(
            two_notes=sum(len(n["text"]) == 2 and all(n["text"]) for n in notes[arm]),
            pair_match=sum(n["pair_match"] for n in notes[arm]),
        )
    d = contrasts(rows)
    a, b, c, blank = totals.values()
    primary = dict(
        gain=b["correct"] - a["correct"] >= 5,
        reversal=b["reversal"] - a["reversal"] >= 2,
        stable=b["stable"] >= a["stable"],
        wins=d["BA"]["wins"] >= 4,
        blank=b["correct"] > blank["correct"],
        **advantages(a, b),
    )
    secondary = {
        arm: all(advantages(z, c).values())
        and c["correct"] - z["correct"] >= 3
        and d["C" + arm]["interval"][0] > 0
        for arm, z in [("A", a), ("B", b)]
    }
    valid = all(
        z["invalid"] <= 0.05 * 48
        and z["forecasts"] > 0
        and z["missing"] <= 0.05 * z["forecasts"]
        and (arm == "blank" or z["two_notes"] >= 11)
        for arm, z in totals.items()
    )
    return dict(
        notes=notes,
        rows=rows,
        totals=totals,
        paired=d,
        valid=valid,
        primary=primary,
        secondary=secondary,
        outcome="inconclusive"
        if not valid
        else "positive"
        if all(primary.values())
        else "negative",
    )


def study(ask):
    result = {"design": {name: design(name, xs) for name, xs in panels().items()}}
    if not all(row["pass"] for z in result["design"].values() for row in z):
        raise ValueError("insufficient structural headroom")
    for stage in ["screen", "execution"]:
        result[stage] = gate(stage, panels()[stage], ask)
        if not result[stage]["pass"]:
            return result
    result["pilot"] = pilot(panels()["pilot"], ask)
    return result


def render(path=LOG, live=False):
    log = Session(path, live)
    result = study(log.ask)
    if log.i != len(log.rows) or log.i > 1256:
        raise ValueError("unexpected record length")
    result["costs"] = costs(log.rows)
    return json.dumps(result, indent=2, sort_keys=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    print(render(live=args.live))
