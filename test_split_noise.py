import unittest
import split_noise as d


class TestStudy(unittest.TestCase):
    def test_mass(self):
        for p in (0, 0.1, 0.25):
            for c in (True, False):
                self.assertAlmostEqual(sum(d.weights(p, c)), 1)
        self.assertEqual(d.weights(0.1, True), [0.9, 0, 0, 0.1])

    def test_clean(self):
        a = ["AB", "AC"]
        qs = ["11000", "10100"]
        self.assertEqual(d.evaluate(a, "AB", qs, 0, False), [0, 0, 0])

    def test_unknown(self):
        self.assertEqual(
            d.evaluate(["AB"], "ABC", ["11000", "11000"], 0, False), [0.125, 0.125, 1]
        )
