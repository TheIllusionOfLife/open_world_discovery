import unittest
import encore_tables as d


class TestStudy(unittest.TestCase):
    def test_upper(self):
        x = d.analyze(d.archived("advice"), "gemma", 128)
        self.assertAlmostEqual(x["strict"]["all"]["field"]["unseen"], 0.7166667)
        self.assertAlmostEqual(x["spaces"]["all"]["field"]["unseen"], 0.6166667)

    def test_status(self):
        self.assertEqual(d.table("0 1 0 1 1 0 1 0", True), "01011010")
        self.assertIsNone(d.table("0 1 0 1 1 0 1 0", False))
        self.assertIsNone(d.table("01011010.", True))

    def test_swapped(self):
        r = d.reassign({a: {"E": "e", "Q": "q", "self": "s"} for a, b in d.PAIRS})
        for a, b in d.PAIRS:
            self.assertEqual(r[a]["replay"], r[b]["field"])
            self.assertEqual(r[a]["self"], r[b]["self"])

    def test_pass(self):
        self.assertFalse(
            d.passes(d.analyze(d.archived("advice"), "gemma", 128)["strict"])
        )
