import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import single_ridge as s
from test_formula_stall import reply


def scripted(q):
    k = int(q["key"].split("/")[2])
    return reply(q, ("3", "2", "4", "5", "6")[k - 1], tokens=4096)


class SingleRidge(TestCase):
    def test_integer_boundaries(self):
        self.assertEqual(s.exclusion([63], 0), "floor")
        self.assertIsNone(s.exclusion([80, 71, 68, 66, 64], 2))
        self.assertEqual(s.exclusion([80, 72, 64], 1), "moving")
        self.assertEqual(s.exclusion([80] * 4, 0), "repetition")
        self.assertIsNone(s.exclusion([80] * 4, 1))
        self.assertEqual(s.exclusion([80] * 5, 1), "repetition")
        self.assertEqual(
            [s.gain_type(x) for x in (None, 7, 8, 15, 16)],
            [None, "small", "intermediate", "intermediate", "material"],
        )
        self.assertEqual(
            [s.final_reason(x) for x in (159, 160)], ["held_floor", "candidate"]
        )
        for confirmed, missing, outcome in [
            (0, 1, "negative"),
            (0, 2, "inconclusive"),
            (1, 1, "inconclusive"),
            (2, 1, "positive"),
        ]:
            reasons = (
                ["candidate"] * confirmed
                + ["interrupted"] * missing
                + ["moving"] * (4 - confirmed - missing)
            )
            self.assertEqual(
                s.decision(reasons),
                dict(lower=confirmed, upper=confirmed + missing, outcome=outcome),
            )

    def test_restricted_input(self):
        q = s.request("dev", 0, 1, [], [])
        good = " " * 54 + "a"
        self.assertEqual(s.decode(reply(q, good), q), (good, "ok"))
        for raw in [
            '{"formula":"1","formula":"2"}',
            '{"formula":42}',
            '{"formula":"a","other":"b"}',
            "[]",
            "",
        ]:
            self.assertIsNone(s.decode(reply(q, raw=raw), q)[0])
        for expr in [
            good + " ",
            "0x1",
            "0b1",
            "0o1",
            "1.5",
            "12",
            "a**2",
            "a/b",
            "y=a",
            "",
        ]:
            self.assertIsNone(s.decode(reply(q, expr), q)[0])
        for changes in [
            dict(reason="length"),
            dict(elapsed=900),
            dict(tokens=None),
            dict(context=4096),
            dict(observed=[4096]),
        ]:
            self.assertIsNone(s.decode(reply(q, **changes), q)[0])

    def test_screen_failure_seals_test_and_charges_invalid(self):
        def ask(q):
            if q["key"] == "dev/1/3":
                return reply(q, reason="length", tokens=4096, inputs=None)
            return scripted(q)

        with patch.object(s, "panels", wraps=s.panels) as p:
            result = s.study(ask, development=True)
            self.assertEqual([c.args[0] for c in p.call_args_list], ["dev", "dev"])
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertFalse(result["passed"])
        self.assertIsNone(result["test"])
        self.assertEqual(result["test_calls"], 0)
        self.assertEqual(result["cost"]["calls"], 8)
        self.assertEqual(result["cost"]["missing_usage"], 1)
        self.assertEqual(result["dev"]["by_reason"]["interrupted"]["calls"], 3)
        self.assertEqual(result["dev"]["systems"][1]["valid"], 2)

    def test_complete_screen_alone_insufficient(self):
        for expr in ["0", "3"]:
            r = s.study(lambda q: reply(q, expr), development=True)
            self.assertEqual(r["cost"]["calls"], 10)
            self.assertFalse(r["passed"])

        def low(q):
            return reply(q, "0") if q["key"].endswith("/5") else scripted(q)

        self.assertFalse(s.study(low, development=True)["passed"])

    def test_panels_fixtures_and_ambiguity(self):
        for stage, n in [("dev", 76), ("test", 236)]:
            w = s.panels(stage, 0, development=True)
            self.assertEqual(
                [len(w.visible), len(w.feedback), len(w.held)], [12, 64, n - 76]
            )
            self.assertEqual(len({x for x, y in w.visible + w.feedback + w.held}), n)
        w = s.f.World("0", [((0, 0, 0, 0), 0)], [((2, 1, 0, 0), 0)], [])
        self.assertEqual(
            s.ambiguity(w), dict(formula="0+max(0,a+b-0)", disagreements=1)
        )
        self.assertIsNone(s.ambiguity(s.f.World("0", w.visible, w.visible, [])))

    def test_complete_fixture_sealed_held_cost_and_gain(self):
        keys = []

        def ask(q):
            stage, j, k = q["key"].split("/")
            keys.append(q["key"])
            self.assertEqual(
                q["body"]["options"]["seed"],
                3520000 + 1000 * (stage == "test") + 100 * int(j) + int(k),
            )
            self.assertEqual(q["body"]["think"], "low")
            self.assertEqual(q["body"]["options"]["temperature"], 1)
            prompt = q["body"]["messages"][0]["content"]
            if k == "5":
                self.assertIn("5 -> 5", prompt)
            self.assertEqual(
                len(prompt.split("a b c d y\n")[1].split("\nPast")[0].splitlines()), 12
            )
            return scripted(q)

        original = s.f.error

        def score(expr, rows):
            if len(rows) >= 160:
                self.assertEqual(len(keys), 30)
            return original(expr, rows)

        with patch.object(s.f, "error", side_effect=score):
            r = s.study(ask, development=True)
        self.assertEqual(
            keys,
            [
                f"{stage}/{j}/{k}"
                for stage, n in [("dev", 2), ("test", 4)]
                for j in range(n)
                for k in range(1, 6)
            ],
        )
        self.assertEqual(r["cost"]["tokens"], 122880)
        self.assertEqual(r["outcome"], "positive")
        self.assertEqual(r["test"]["complete"], 4)
        self.assertEqual(r["test"]["windows"]["edits"]["calls"], 12)
        self.assertEqual([x["lower"] for x in r["test"]["omit"]], [3] * 4)
        p = r["test"]["systems"][0]
        self.assertEqual(
            (p["novel"], p["gain"], p["selected"], p["held"]), (3, 0, "2", 320)
        )

    def test_rejected_predictions_alias_tie_and_partial_gain(self):
        def ask(q):
            if q["stage"] == "dev":
                return scripted(q)
            _, j, k = q["key"].split("/")
            if j == "3" and k == "1":
                return reply(q, reason="length")
            rows = [
                ("2", "-2", "2+0", "2*1"),
                ("2", "2", "4", "4+0", "4"),
                ("3", "3", "2"),
            ]
            return reply(q, rows[int(j)][int(k) - 1])

        t = s.study(ask, development=True)["test"]
        self.assertEqual(
            t["reasons"], ["repetition", "repetition", "moving", "interrupted"]
        )
        self.assertEqual(t["outcome"], "negative")
        self.assertEqual((t["lower"], t["upper"], t["complete"]), (0, 1, 1))
        a, b, c, d = t["systems"]
        self.assertEqual((a["valid"], a["selected"], a["novel"]), (4, "2", 0))
        self.assertEqual((b["novel"], b["selected"]), (1, "2"))
        self.assertEqual((c["gain"], c["gain_type"]), (64, "material"))
        self.assertIsNone(d["held"])
        self.assertIsNone(d["gain"])
        self.assertEqual(t["by_reason"]["repetition"]["calls"], 9)

    def test_drift_pending_extra_offline(self):
        with self.assertRaisesRegex(ValueError, "generation budget"):
            s.study(lambda q: reply(q, tokens=4097), development=True)
        with self.assertRaisesRegex(ValueError, "request drift"):
            s.study(lambda q: reply(q | dict(runtime="other")), development=True)
        with (
            TemporaryDirectory() as tmp,
            patch.object(s.f.Recorder, "send", side_effect=AssertionError),
        ):
            p = Path(tmp) / "log"
            with self.assertRaisesRegex(ValueError, "missing"):
                s.replay(p, development=True)
            rows = []

            def ask(q):
                rows.append(reply(q, reason="length"))
                return rows[-1]

            expected = s.study(ask, development=True)
            p.write_text(json.dumps(rows[0]) + "\n")
            self.assertEqual(s.replay(p, development=True), expected)
            p.write_text(p.read_text() * 2)
            with self.assertRaisesRegex(ValueError, "extra"):
                s.replay(p, development=True)
            Path(str(p) + ".pending").touch()
            with self.assertRaisesRegex(RuntimeError, "unresolved"):
                s.replay(p, live=True, development=True)

    def test_recorded_live_search_reproduces_exactly_without_inference(self):
        with patch.object(s.f.Recorder, "send", side_effect=AssertionError):
            r = s.replay()
        self.assertEqual(
            json.dumps(r, indent=2) + "\n", s.LOG.with_suffix(".json").read_text()
        )
        self.assertEqual(r["cost"]["calls"], 25)
        self.assertEqual(r["cost"]["missing_usage"], 0)
        t = r["test"]
        self.assertEqual((t["lower"], t["upper"], t["outcome"]), (1, 1, "negative"))
        self.assertEqual([x["valid"] for x in t["systems"]], [4, 5, 3, 3])
        self.assertEqual([x["gain"] for x in t["systems"]], [11, 0, 17, 189])
        self.assertEqual([x["held"] for x in t["systems"]], [909, 713, 592, 1643])
        self.assertEqual([x["upper"] for x in t["omit"]], [1, 0, 1, 1])
        p = t["systems"][1]
        self.assertEqual((p["novel"], p["best"]), (3, [212] * 5))
        w = s.panels("test", 1)
        vs = []
        for trial in p["steps"]:
            v = [s.f.evaluate(trial["formula"], x) for x, _ in w.feedback]
            vs.append(v)
        self.assertEqual(
            [
                min(sum(a != b for a, b in zip(vs[i], v, strict=True)) for v in vs[:i])
                for i in (2, 3, 4)
            ],
            [56, 26, 42],
        )
