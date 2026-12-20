import unittest
import pulse_audit as study


class TestStudy(unittest.TestCase):
    def test_cost_tamper(self):
        with self.assertRaises(ValueError):
            study.cost([{"key": "a", "tokens": [2, 3]}], {"calls": 1, "tokens": [3, 2]})

    def test_note_removal(self):
        with self.assertRaises(ValueError):
            study.verify_note("Optional note: carryover\nGive ONLY", "")

    def test_unauthorized_source(self):
        with self.assertRaises(ValueError):
            study.verify_note("Optional note: try x\nGive ONLY", "try y")

    def test_inheritance(self):
        self.assertEqual(study.sequence("rotate", 0)[:6], study.sequence("once", 0)[:6])
        self.assertNotEqual(
            study.sequence("rotate", 0)[6], study.sequence("once", 0)[6]
        )
