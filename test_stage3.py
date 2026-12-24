import unittest
from itertools import product
from unittest.mock import Mock

import stage3 as s
from after_worlds import plans, score


class Execution(unittest.TestCase):
    def test_common_format_and_key(self):
        for i, layout in product(range(10), s.LAYOUTS):
            board = s.board("execute", i, i % 2, layout)
            self.assertEqual(len(set(board.codes)), 3)
            oracle = max(plans(), key=lambda p: score(board.rows, p))
            for first, bit, expected in [
                (None, None, oracle[0]),
                (oracle[0], 0, oracle[1]),
                (oracle[0], 1, oracle[2]),
            ]:
                a = board.prompt(s.RULE, first, bit)
                self.assertEqual(
                    a.replace(s.RULE, "own"), board.prompt("own", first, bit)
                )
                self.assertIn(board.codes[expected], a)
                self.assertEqual(
                    board.choose(
                        lambda p, n: board.codes[expected], s.RULE, first, bit
                    ),
                    expected,
                )
            self.assertTrue(
                s.check_board(
                    board, Mock(side_effect=[board.codes[k] for k in oracle])
                )["passed"]
            )
        self.assertLessEqual(len(s.RULE), 240)
        self.assertEqual(len(s.LAYOUTS), 8)

    def test_failed_layout_and_futility(self):
        for reply in ("", "11", "000", "0"):
            ask = Mock(return_value=reply)
            result = s.execution(ask)
            self.assertFalse(result["passed"])
            self.assertEqual(result["failed"], 2)
            self.assertEqual(ask.call_count, 2)
            self.assertEqual(result["unattempted"], 8)

    def test_threshold_and_missed_branch(self):
        def judge(board, ask):
            return dict(passed=ask())

        with unittest.mock.patch("stage3.check_board", side_effect=judge):
            r = s.execution(Mock(side_effect=[True] * 7 + [False] + [True] * 72))
        self.assertTrue(r["passed"])
        self.assertEqual(r["full"], 9)
        self.assertEqual(len(r["boards"]), 10)
        self.assertNotEqual(
            s.board("execute", 0, 0, s.LAYOUTS[0]).rows,
            s.board("unseen", 0, 0, s.LAYOUTS[0]).rows,
        )

    def test_mechanical_rule_from_displayed_text(self):
        for i, layout in product(range(10), s.LAYOUTS):
            b = s.board("execute", i, i % 2, layout)
            self.assertTrue(s.check_board(b, s.execute_rule)["passed"])
            first = b.choose(s.execute_rule, s.RULE)
            self.assertIsNotNone(b.choose(s.execute_rule, s.RULE, first, None))
        with self.assertRaises(ValueError):
            s.execute_rule("not a board", 2)

    def test_invalid_choice_not_imputed(self):
        b = s.board("execute", 0, 0, s.LAYOUTS[0])
        first = b.choose(s.execute_rule, s.RULE)
        answer = b.codes[first]
        r = s.check_board(b, Mock(side_effect=[answer, answer, "11"]))
        self.assertEqual(r["actions"], [first, None, None])
        self.assertFalse(r["passed"])

    def test_http_failure_is_recorded_once_and_never_retried(self):
        import tempfile
        from pathlib import Path
        import json

        with tempfile.TemporaryDirectory() as d:
            lab = s.Lab("test362", False, True)
            lab.path = Path(d) / "events"
            lab.live = True
            with unittest.mock.patch(
                "decision_lab.api",
                side_effect=RuntimeError("local inference failed: 500"),
            ) as call:
                self.assertEqual(lab.ask("test", 2), "")
                call.assert_called_once()
            row = json.loads(lab.path.read_text())
            self.assertEqual(row["reason"], "http_500")
            self.assertIsNone(row["tokens"])
            self.assertEqual(lab.finish()["invalid"], 1)
            self.assertEqual(s.counts("lab_stage3", [row])["http_error"], 1)

    def test_bound_does_not_count_unattempted_as_wrong(self):
        failed = s.execution(Mock(return_value=""))
        self.assertEqual(failed["maximum_full"], 8)
        self.assertEqual(failed["full"], 0)
        self.assertEqual(failed["unattempted"], 8)
        self.assertEqual(s.execution(s.execute_rule)["maximum_full"], 10)

    def test_failed_requests_have_unknown_token_cost(self):
        lab = s.Lab("stage3", False, True)
        result = s.run(lab)
        self.assertIsNone(result["quality"]["tokens"])
        self.assertEqual(result["missing"]["http_error"], 2)
        self.assertEqual(result["stage3"], "unmeasured")
        self.assertEqual(result["execution"]["unattempted"], 8)

    def test_recovery_keeps_transport_failures_separate(self):
        original = {"quality": {"calls": 2}, "invalid_actions": 2}
        recovery = {"quality": {"calls": 3}, "invalid_actions": 0}
        with unittest.mock.patch("stage3.run", side_effect=[original, recovery]) as run:
            result = s.report(False)
        self.assertEqual(result["initial"], original)
        self.assertEqual(result["recovery"], recovery)
        self.assertEqual(
            [c.args[0].path.stem for c in run.call_args_list],
            ["lab_stage3", "lab_stage3_recovery"],
        )
        self.assertTrue(all(not c.args[0].live for c in run.call_args_list))

    def test_recovery_accuracy_against_rendered_instructions(self):
        import json
        from collections import Counter

        lab = s.Lab("stage3_recovery", False, True)
        hits = Counter()
        for line in lab.rows:
            row = json.loads(line)
            prompt = row["request"]["body"]["messages"][0]["content"]
            self.assertEqual(row["reason"], "stop")
            self.assertLessEqual(row["elapsed"], 900)
            first = prompt.splitlines()[-1].startswith("Choose the first test.")
            hit = json.loads(row["raw"]) == s.execute_rule(prompt, 2)
            hits[first, hit] += 1
        self.assertEqual(hits, {(True, True): 19, (True, False): 2, (False, True): 38})
        result = s.run(lab)
        self.assertEqual(result["actions"]["first"], dict(requests=21, correct=19))
        self.assertEqual(result["actions"]["second"], dict(requests=38, correct=38))
        self.assertFalse(result["execution"]["passed"])
        self.assertEqual(result["execution"]["full"], 2)
        self.assertEqual(result["execution"]["unattempted"], 6)
        self.assertEqual(result["execution"]["maximum_full"], 8)
