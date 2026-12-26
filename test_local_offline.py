from pathlib import Path
import unittest
import subprocess
import local_offline as local


class Offline(unittest.TestCase):
    def test_exact_workflow(self):
        raw = Path(".github/workflows/ci.yml").read_bytes()
        steps = local.commands(raw)
        self.assertEqual(len(steps), 98)
        self.assertEqual(steps[0], "uv run python -m unittest -v")
        self.assertIn("assay_*.py", steps[-1])
        with self.assertRaises(ValueError):
            local.commands(raw + b"\n")

    def test_broken_pipeline_fails(self):
        with self.assertRaises(subprocess.CalledProcessError):
            local.execute(Path.cwd(), "false | true")
