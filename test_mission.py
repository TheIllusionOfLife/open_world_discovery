"""Also runs in shallow CI and the local archive runner without a .git directory."""
import subprocess
import sys
import unittest


class MissionTest(unittest.TestCase):
    def test_project_ledger(self):
        subprocess.run([sys.executable, "mission/gate.py", "tree"], check=True)
