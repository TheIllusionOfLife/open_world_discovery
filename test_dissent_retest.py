import unittest
import dissent_retest as d


class TestStudy(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(d.items()), 7)
        for r in d.items():
            self.assertLess(d.cost(r, [0, 1]), d.cost(r, [1, 1]))
            self.assertLess(d.cost(r, [0, 1]), d.cost(r, [0, 0]))

    def test_normalization(self):
        r = d.items()[0]
        self.assertAlmostEqual(d.cost(r, [0, 1]), r["loss"]["center"])
