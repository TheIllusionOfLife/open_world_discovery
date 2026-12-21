import unittest
import lever_robust as d


class TestStudy(unittest.TestCase):
    def test_balance(self):
        self.assertEqual(d.rates([0, 0, 0, 1], [0, 0, 0, 0]), (0.25, 0.5))
        with self.assertRaises(ValueError):
            d.rates([1], [1])

    def test_lenient(self):
        self.assertEqual(len(d.saved()), 33)
        self.assertEqual(d.saved()["adviser/cpu/1/0"], (0, 2, 3))

    def test_replica(self):
        for k in ("cpu", "bike"):
            self.assertAlmostEqual(
                d.panel(k)["random"]["mean"], d.evaluate(k, 3)["random"], places=6
            )
