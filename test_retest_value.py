import unittest
import retest_value as d


class TestStudy(unittest.TestCase):
    def test_one(self):
        pop = ["0000", "1111"]
        self.assertAlmostEqual(d.risk(pop, [0.5, 0.5], None, 0.05), 0.5)
        self.assertAlmostEqual(d.risk(pop, [0.5, 0.5], 0, 0.05), 0.05)
        self.assertEqual(d.choose(pop, [0.9, 0.1], [0], 0.05), 0)

    def test_null(self):
        self.assertAlmostEqual(d.risk(["0000", "0111"], [0.5, 0.5], 0, 0.2), 0.5)

    def test_prior(self):
        self.assertEqual(d.mass(["0", "1"], ["0"], {}, 0.1, 0.3), [0.35, 0.35, 0.3])

    def test_opt(self):
        r = d.study(1)
        self.assertLessEqual(r[-2], min(r[:-2]) + 1e-9)
