import unittest
import dissent_meter as d


class TestStudy(unittest.TestCase):
    def test_regret(self):
        self.assertEqual(d.costs([1, 2], 0.15), [0.3, 0.15])
        self.assertEqual(d.costs([2, 1], 0.35), [0.3, 0.35])
        self.assertEqual(d.costs([2, 2], 0.2), [0, 0.2])

    def test_crossover(self):
        self.assertEqual(d.costs([1, 1.3], 0.03).index(0.03), 1)
        self.assertLess(d.costs([1, 1.3], 0.12)[0], 0.12)
