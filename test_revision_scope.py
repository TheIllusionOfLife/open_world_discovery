"""The development fixtures have no contact with the live endpoint."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

import revision_scope as r
from test_formula_stall import reply


def response(q, zero="0", one="0", **changes):
    return reply(q, raw=json.dumps({"zero": zero, "one": one}), **changes)


def fixture(q):
    arm = q["arm"]
    k = int(q["key"].split("/")[-1])
    if arm == "start":
        return response(q)
    if arm == "whole":
        return response(q, *r.DEV)
    if k % 2 == 0:
        return response(q, r.DEV[0], "")
    return response(q, "", r.DEV[1])


class RevisionScope(TestCase):
    def test_independent_panels_and_development_witness(self):
        for j in range(4):
            w = r.panels(j, development=True)
            self.assertEqual(list(map(len, w)), [20, 64, 160])
            self.assertEqual(len({x[:3] for panel in w for x, y in panel}), 244)
            for panel in w:
                self.assertEqual(sum(x[3] for x, y in panel), len(panel) // 2)
                self.assertEqual(r.loss(r.DEV, panel), [0, 0])

    def test_size_does_not_count_as_scope(self):
        old = ["b", "c"]
        p = r.make_request(0, "partial", 2, [], [], old, [0, 0])
        w = r.make_request(0, "whole", 2, [], [], old, [0, 0])
        self.assertEqual(r.decode(response(p, "a", ""), p, old), (["a", "c"], "ok"))
        self.assertEqual(r.decode(response(p, "", "a"), p, old), (["b", "a"], "ok"))
        self.assertEqual(r.decode(response(w, "a", "c"), w, old), (["a", "c"], "ok"))
        for q, a, b in [
            (w, "a", ""),
            (p, "a", "a"),
            (p, "", ""),
            (w, "d", "a"),
            (p, "a**2", ""),
            (p, "a+" * 28 + "a", ""),
            (p, " ", "c"),
            (p, "0x2", ""),
        ]:
            self.assertIsNone(r.decode(response(q, a, b), q, old)[0])
        for changes in [
            dict(reason="length"),
            dict(context=None),
            dict(reason="ok"),
            dict(tokens=4100),
            dict(elapsed=900),
            dict(raw='{"zero":"1","zero":"a","one":""}'),
        ]:
            row = response(p, "a", "") | changes
            self.assertIsNone(r.decode(row, p, old)[0])
        self.assertEqual(old, ["b", "c"])

    def test_36_calls_cost_order_isolation_and_no_early_holdout(self):
        seen = {}
        original = r.loss

        def guarded_loss(pair, panel):
            if len(panel) == 160:
                self.assertEqual(len(seen), 36)
            return original(pair, panel)

        def ask(q):
            seen[q["key"]] = q["body"]
            return fixture(q)

        with patch.object(r, "loss", side_effect=guarded_loss):
            s = r.study(ask, development=True)
        self.assertEqual(len(seen), 36)
        self.assertEqual(s["cost"]["calls"], 36)
        self.assertEqual(s["cost"]["tokens"], 36 * 113)
        self.assertEqual(s["outcome"], "negative")
        self.assertEqual(s["completion_difference"], 0)
        self.assertEqual(s["held_difference"], 0)
        for arm in r.ARMS:
            self.assertEqual(s["arms"][arm]["complete"], 4)
            self.assertEqual(s["arms"][arm]["all_five"], 4)
            self.assertEqual(s["arms"][arm]["cost"]["calls"], 20)
        for task in s["tasks"]:
            self.assertEqual(task["whole"]["held"], [0, 0])
            self.assertEqual(task["partial"]["held"], [0, 0])
            self.assertEqual(task["whole"]["steps"][0]["changed"], [True, True])
            self.assertEqual(task["partial"]["steps"][0]["changed"], [True, False])
            self.assertEqual(task["partial"]["steps"][1]["changed"], [False, True])
            self.assertFalse(task["partial"]["steps"][-1]["accepted"])
        self.assertEqual(
            list(seen)[:5],
            ["0/start/1", "0/whole/2", "0/partial/2", "0/partial/3", "0/whole/3"],
        )
        for j in range(4):
            for k in range(2, 6):
                a, b = [seen[f"{j}/{arm}/{k}"] for arm in r.ARMS]
                self.assertEqual(a["options"], b["options"])
                self.assertEqual(a["options"]["seed"], 3317000 + 100 * j + k)
                self.assertEqual(a["format"], b["format"])
                if k == 2:
                    self.assertEqual(
                        a["messages"][0]["content"].split(r.HINT["whole"])[0],
                        b["messages"][0]["content"].split(r.HINT["partial"])[0],
                    )
        self.assertNotIn(r.DEV[1], seen["0/partial/3"]["messages"][0]["content"])
        self.assertIn(r.DEV[1], seen["0/whole/3"]["messages"][0]["content"])

    def test_interruption_keeps_incumbent_and_the_other_arm(self):
        def ask(q):
            if q["key"] in ("0/start/1", "0/partial/3", "1/whole/2", "3/whole/4"):
                return response(q, reason="length")
            return fixture(q)

        s = r.study(ask, development=True)
        self.assertEqual(s["cost"]["calls"], 36)
        self.assertEqual(s["tasks"][0]["initial"], ["0", "0"])
        self.assertEqual(s["arms"]["partial"]["complete"], 3)
        self.assertEqual(s["arms"]["whole"]["complete"], 2)
        self.assertEqual(s["arms"]["whole"]["all_five"], 1)
        self.assertEqual(s["arms"]["partial"]["all_five"], 3)
        self.assertEqual(s["tasks"][0]["partial"]["steps"][1]["status"], "length")
        self.assertEqual(s["tasks"][0]["partial"]["held"], [0, 0])
        self.assertEqual(s["outcome"], "positive")
        self.assertEqual(s["completion_difference"], 1)
        self.assertEqual([v["completion"] for v in s["omit"]], [2, 0, 1, 0])

    def test_failed_start_valid_revisions_and_no_false_stalls(self):
        def ask(q):
            if q["arm"] == "start":
                return response(q, reason="length")
            return response(q, "", "0") if q["arm"] == "partial" else response(q)

        s = r.study(ask, development=True)
        for arm in r.ARMS:
            self.assertEqual(s["arms"][arm]["complete"], 4)
            self.assertEqual(s["arms"][arm]["all_five"], 0)
            self.assertFalse(any(t[arm]["candidate"] for t in s["tasks"]))

    def test_decision_and_candidate_boundaries(self):
        self.assertTrue(r.passes(3, 2, 80))
        self.assertFalse(r.passes(3, 2, 81))
        self.assertFalse(r.passes(3, 3, 0))
        self.assertFalse(r.passes(2, 0, -100))
        self.assertTrue(r.candidate(True, 71, 64, 160))
        self.assertFalse(r.candidate(True, 72, 64, 160))
        self.assertFalse(r.candidate(True, 69, 63, 161))
        self.assertFalse(r.candidate(False, 71, 64, 160))
        self.assertFalse(r.candidate(True, 71, 64, 159))

    def test_request_identity_and_completeness(self):
        rows = []

        def ask(q):
            rows.append(fixture(q))
            return rows[-1]

        s = r.study(ask, development=True)
        with (
            TemporaryDirectory() as tmp,
            patch.object(r.f.Recorder, "send", side_effect=AssertionError),
        ):
            path = Path(tmp) / "z.jsonl"

            def play(seq):
                path.write_text("".join(json.dumps(x) + "\n" for x in seq))
                return r.replay(path, development=True)

            self.assertEqual(play(rows), s)
            for other in (rows[1:], rows[:-1], rows + rows[-1:]):
                with self.assertRaises(ValueError):
                    play(other)

    def test_registered_requests_and_measures(self):
        with patch.object(r.f.Recorder, "send", side_effect=AssertionError):
            result = r.replay()
        self.assertEqual(
            json.dumps(result, indent=2) + "\n", r.LOG.with_suffix(".json").read_text()
        )
        self.assertEqual(result["outcome"], "negative")
        self.assertEqual(result["completion_difference"], -1)
        self.assertEqual(result["held_difference"], -727)
        self.assertEqual(
            [row["held"] for row in result["omit"]], [-236, -727, -658, -560]
        )
        self.assertEqual(
            [sum(t["initial_held"]) for t in result["tasks"]], [619, 377, 712, 500]
        )
        for mode, valid, complete, kept, losses in (
            ("whole", 7, 1, 3, [619, 0, 712, 485]),
            ("partial", 11, 0, 9, [128, 0, 643, 318]),
        ):
            arm = result["arms"][mode]
            self.assertEqual([sum(t[mode]["held"]) for t in result["tasks"]], losses)
            self.assertEqual(
                (arm["valid"], arm["complete"], arm["all_five"], arm["accepted"]),
                (valid, complete, complete, kept),
            )
            self.assertEqual(arm["candidates"], [])
        rows = [json.loads(z) for z in r.LOG.read_text().splitlines()]
        self.assertEqual(len(rows), 36)
        for z in rows:
            self.assertEqual(z["context"], 8192)
            if z["reason"] == "length":
                self.assertEqual((z["tokens"], z["raw"]), (4096, ""))
        for j, formula in enumerate(r.LAWS):
            shown, feedback, held = r.panels(j)
            self.assertEqual(len({x[:3] for x, y in shown + feedback + held}), 244)
            self.assertEqual(r.loss(formula, shown + feedback + held), [0, 0])

    def test_smoke_probe_is_separate_from_the_four_systems(self):
        from random import Random
        from itertools import product

        # Before the protocol: 84 draws, no held panel, shorter prompt.
        draws = Random(86001).sample(list(product(range(-3, 4), repeat=3)), 84)
        data = [
            ((a, b, c, i % 2), abs(a - c) + b if i % 2 else a * b - abs(c))
            for i, (a, b, c) in enumerate(draws)
        ]
        table = "\n".join(" ".join(map(str, (*x, y))) for x, y in data[:20])
        zero = ["0", "0"]
        inc = r.describe(zero, r.loss(zero, data[20:]))
        log = r.f.Recorder(r.LOG.with_name("revision_scope_dev.jsonl"), False)
        self.assertEqual(len(log.rows), 3)
        for mode in ["start", *r.ARMS]:
            info = "" if mode == "start" else f"Incumbent {inc}.\n"
            q = r.f.b.request(
                f"dev/{mode}/1", r.INTRO + table + "\n" + info + r.HINT[mode], None
            )
            q["body"]["options"]["seed"] = 3316001 + int(mode != "start")
            q["body"]["format"] = r.SCHEMA
            self.assertEqual(
                r.decode(log(q), q, zero)[1], "length" if mode == "start" else "ok"
            )
