import unittest
import split_ledger as d


class TestStudy(unittest.TestCase):
    def test_balance(self):
        for h, o in d.worlds():
            p, n = d.notes(h, o)
            self.assertEqual((len(p), len(n)), (2, 2))
            self.assertFalse(set(p) & set(d.compat(o)))
            self.assertTrue(set(n) < set(d.compat(o)))
            self.assertEqual(d.machine(h, o, p), 1)
            self.assertAlmostEqual(d.machine(h, o, n), 1 / 3, places=6)

    def test_parser(self):
        self.assertEqual(d.pair("CA"), "AC")
        for w in ["AA", "AC now", ""]:
            self.assertIsNone(d.pair(w))
