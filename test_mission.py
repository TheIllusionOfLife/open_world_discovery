"""Also runs in shallow CI and the local archive runner without a .git directory."""

import json
import subprocess
import sys
import unittest
from pathlib import Path


class MissionTest(unittest.TestCase):
    def test_project_ledger(self):
        subprocess.run([sys.executable, "mission/gate.py", "tree"], check=True)

    def test_example_uses_project_evidence(self):
        charter = json.loads(Path("mission/charter.json").read_text())
        example = json.loads(Path("mission/plan.json").read_text())
        history = json.loads(Path("mission/history.json").read_text())
        self.assertEqual(example["mission"], charter["id"])
        self.assertIn(example["route"], charter[example["role"]])
        self.assertIn(
            example["source"],
            {history["commit"] + ":" + row["path"] for row in history["findings"]},
        )
        self.assertTrue(Path(charter["plan"]).is_file())
