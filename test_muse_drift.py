import unittest
import muse_drift as d


class TestStudy(unittest.TestCase):
    def test_mass(self):
        for c in (True, False):
            self.assertAlmostEqual(sum(d.flips(0.25, c)), 1)
            self.assertEqual(sum(d.prior(c, 2)), 1 if not c else 14)

    def test_clean(self):
        m, y = d.world("drift", 3)
        for p in ["BB", "BV", "VV"]:
            for a in [True, False]:
                h, s = d.evaluate(m, y, p, a, d.prior(False, 0), d.flips(0, False))
                self.assertAlmostEqual(h, d.cost(m, y, p, a))
                self.assertAlmostEqual(h, s)

    def test_unknown(self):
        self.assertEqual(d.flips(0.25, True), [0.75, 0, 0, 0.25])
