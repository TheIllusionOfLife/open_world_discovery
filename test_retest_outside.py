import unittest
import retest_outside as d


class TestStudy(unittest.TestCase):
    def test_out(self):
        for t in d.cards():
            a = d.expand(t["pair"])
            self.assertEqual(len(set(a)), 8)
            self.assertEqual(len(d.outside(t)), 3)
            self.assertTrue(set(d.outside(t)) <= set(a) - set(t["pair"]))

    def test_old(self):
        a, b = d.paired(0)
        for k in a:
            self.assertAlmostEqual(a[k][0], b[k][0])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            d.expand(["0000", "1111"])
