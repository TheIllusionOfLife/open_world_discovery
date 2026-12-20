import unittest
import dissent_patch as d


class TestStudy(unittest.TestCase):
    def test_masks(self):
        self.assertEqual(d.masks(5)[4], {0, 1, 4, 5})
        self.assertEqual(d.masks(5)[2], {4, 5, 6, 7})

    def test_regression(self):
        self.assertEqual(d.delta({1, 2}, {1, 3}), (1, 1))
        self.assertEqual(d.delta(set(), {1, 3}), (0, 2))

    def test_exhaustive(self):
        self.assertEqual(len(d.pairs()), 120)
        self.assertAlmostEqual(sum(d.environs()["line"]), 1)
        self.assertEqual(d.assess(0, [0, 1], d.environs()["line"], "local")[1], 0)
