import unittest
import forge_transfer as d


class TestStudy(unittest.TestCase):
    def test_inputs(self):
        self.assertEqual(d.project("heat", tuple(range(1, 11))), tuple(range(1, 10)))
        self.assertEqual(d.project("power", (1, 2, 3, 4, 5)), (1, 2, 3, 4, 5))
        with self.assertRaises(ValueError):
            d.project("power", (1, None, 3, 4, 5))

    def test_groups(self):
        for k in ("heat", "power"):
            parts = d.split(k)
            self.assertEqual(len(parts), 7)
            groups = [{d.key(k, r) for r in t} for t in parts]
            self.assertEqual(sum(map(len, groups)), len(set.union(*groups)))
            self.assertGreaterEqual(len(parts[0]), 21)

    def test_gate(self):
        a = dict(real=90, initial=91, reverse=92, cover=90.5, shuffled=93)
        self.assertTrue(d.passed(a))
        self.assertFalse(d.passed(a | dict(reverse=90.4)))

    def test_ledger(self):
        self.assertEqual(d.usage()["calls"], 454)

    def test_ties(self):
        self.assertEqual(d.nearest([1, 1 + 1e-14, 1, 0], [2, 1, 3, 0]), [3, 0, 1])
