import json
import unittest
from pathlib import Path

import study_quality as q


class Quality(unittest.TestCase):
    def test_missing(self):
        reports = q.audit()
        self.assertEqual(reports["after_first"]["length"], 45)
        self.assertEqual(reports["transfer_switchback"]["length"], 38)
        self.assertEqual(reports["transfer_switchback"]["overlong_notes"], 3)
        self.assertEqual(reports["transfer_witness"]["overlong_notes"], 9)
        self.assertEqual(reports["transfer_formatting"]["notes"], 24)
        self.assertEqual(reports["transfer_commitment"]["length"], 72)
        self.assertEqual(reports["transfer_commitment_enum"]["length"], 0)
        self.assertEqual(reports["lab_decoder"]["calls"], 240)

    def test_one_reason_per_call(self):
        row = {
            "request": {"body": {"prompt": "Save in 220 characters."}},
            "raw": "x" * 221,
            "reason": "length",
        }
        self.assertEqual(q.counts("transfer_witness", [row])["overlong_notes"], 0)
        row["reason"] = "stop"
        self.assertEqual(q.counts("transfer_witness", [row])["overlong_notes"], 1)

    def test_reports(self):
        data = q.audit()
        for file in Path("evidence").glob("transfer_*.jsonl"):
            parent = q.parent(file.stem)
            report = json.loads(file.with_name(parent + ".json").read_text())
            self.assertEqual(report["missing_by_log"][file.stem], data[file.stem])

    def test_after_results_keep_original_scoring_and_log_counts(self):
        for file in Path("evidence").glob("after_*.jsonl"):
            result = json.loads(file.with_suffix(".json").read_text())
            self.assertIn("result", result)
            self.assertEqual(
                result["missing_by_log"][file.stem], q.audit(file.stem)[file.stem]
            )
