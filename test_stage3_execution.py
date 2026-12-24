import unittest
from collections import Counter
from unittest.mock import Mock

import stage3 as s
from after_worlds import plans, score


class MechanicalFallback(unittest.TestCase):
    def test_balance_and_invariants(self):
        prompts = set()
        for family in (0, 1):
            for start in (0, 6):
                names, codes, positions = Counter(), Counter(), Counter()
                for i in range(start, start + 6):
                    b = s.delegation_board(i, family)
                    prompts.add(b.prompt(s.RULE))
                    a = b.choose(s.execute_rule, s.RULE)
                    names[a] += 1
                    codes[b.codes[a]] += 1
                    positions[b.menu.index(a)] += 1
                    for root in range(3):
                        ask = Mock(return_value=b.codes[root])
                        r = s.paired_choice(b, ask)
                        ask.assert_called_once_with(b.prompt(s.RULE), 2)
                        self.assertEqual(
                            r["hybrid"],
                            max(score(b.rows, t) for t in plans() if t[0] == root),
                        )
                        self.assertEqual(
                            r["machine"], max(score(b.rows, t) for t in plans())
                        )
                        self.assertEqual(
                            r["fixed"],
                            max(score(b.rows, t) for t in plans() if t[1] == t[2]),
                        )
                for c in names, codes, positions:
                    self.assertEqual(sorted(c.values()), [2, 2, 2])
        self.assertEqual(len(prompts), 24)

    def test_no_loss_and_missing(self):
        perfect = s.compare_execution(s.execute_rule)
        self.assertEqual(perfect["decision"], "below_margin")
        for f in perfect["families"].values():
            self.assertEqual(f["gain_pp"], 0)
        bad = Mock(return_value="11")
        missing = s.compare_execution(bad)
        self.assertEqual(bad.call_count, 24)
        self.assertEqual(missing["decision"], "inconclusive")
        for f in missing["families"].values():
            self.assertIsNone(f["gain_pp"])

    def test_requires_both_families(self):
        def worst(p, n):
            return "01" if s.execute_rule(p, n) != "01" else "00"

        self.assertEqual(s.compare_execution(worst)["decision"], "validate_full")

        def mixed(p, n):
            return worst(p, n) if len(p.splitlines()) < 15 else s.execute_rule(p, n)

        self.assertEqual(s.compare_execution(mixed)["decision"], "below_margin")

    def test_retry_only_unanswered_server_errors(self):
        original = Mock()
        retry = Mock()
        original.ask.return_value = ""
        retry.ask.return_value = "01"
        retry.last = {"reason": "stop", "raw": '"01"'}
        for reason, raw in [
            ("stop", ""),
            ("length", ""),
            ("timeout", ""),
            ("http_500", "some text"),
        ]:
            original.last = {"reason": reason, "raw": raw}
            self.assertEqual(s.ask_with_recovery(original, retry, "same", 2), "")
        retry.ask.assert_not_called()
        original.last = {"reason": "http_500", "raw": ""}
        self.assertEqual(s.ask_with_recovery(original, retry, "same", 2), "01")
        retry.ask.assert_called_once_with("same", 2)
        retry.last = {"reason": "http_500", "raw": ""}
        retry.ask.return_value = ""
        with self.assertRaisesRegex(RuntimeError, "retry"):
            s.ask_with_recovery(original, retry, "same", 2)

    def test_trace_valid_first_actions_separately_from_aborted_run(self):
        import json
        from pathlib import Path

        out = s.study(False)
        audit = out["provenance"]
        self.assertEqual(audit["aborted_gate"]["http_errors"], 2)
        self.assertEqual(audit["recovered_gate"]["valid_actions"], 59)
        fallback = audit["mechanical_fallback"]
        self.assertEqual(fallback["valid_actions"], 24)
        self.assertEqual(fallback["invalid_actions"], 0)
        self.assertEqual(fallback["http_errors"], 3)
        self.assertEqual(fallback["retry_for_request"], [2, 4, 5])
        folder = Path("evidence")
        first = list(
            map(
                json.loads,
                (folder / "lab_stage3_delegate.jsonl").read_text().splitlines(),
            )
        )
        retries = list(
            map(
                json.loads,
                (folder / "lab_stage3_delegate_retry.jsonl").read_text().splitlines(),
            )
        )
        for n, r in zip(fallback["retry_for_request"], retries, strict=True):
            self.assertEqual(first[n - 1]["reason"], "http_500")
            self.assertEqual(first[n - 1]["request"]["body"], r["request"]["body"])
            first[n - 1] = r
        self.assertEqual(len(first), 24)
        for i, row in enumerate(first):
            self.assertEqual(row["reason"], "stop")
            self.assertLessEqual(row["elapsed"], 900)
            b = s.delegation_board(i // 2, i % 2)
            selected = b.codes.index(json.loads(row["raw"]))
            rec = out["mechanical_fallback"]["records"][("order", "vote")[i % 2]][
                i // 2
            ]
            self.assertEqual(selected, rec["hybrid_plan"][0])
            self.assertAlmostEqual(rec["hybrid"], score(b.rows, rec["hybrid_plan"]))
