import unittest
import frontier_cut as m


class Tests(unittest.TestCase):
    def test_score(self):
        x = m.trial("cell", "unit", dict(live="A", private="B"), "B")
        self.assertEqual(x["scores"]["voluntary"], x["scores"]["private"])
        self.assertEqual(x["scores"]["live"], x["values"][0])
        self.assertEqual(len(x["plans"]["A"]), 2)

    def test_solo(self):
        n = m.notes(2)
        self.assertEqual(n["before"], "")
        self.assertIn("regret", n["fact"])
        for k in ("live", "replay", "private", "static"):
            self.assertNotIn("regret", n[k])
