import unittest
import dissent_third as d


class TestStudy(unittest.TestCase):
    def test_perfect(self):
        self.assertEqual(d.errors([{0}, {1}]), 2)
        self.assertEqual(d.after([{0}, {1}], 1), 0)

    def test_bounds(self):
        a = d.extend((1, 2))
        self.assertLessEqual(a["adaptive"], a["fixed"])
        self.assertLessEqual(a["fixed"], a["random"])
        self.assertLessEqual(a["balance"], a["base"])

    def test_consistency(self):
        for q in ((1, 2), (0, 5), (7, 8)):
            self.assertAlmostEqual(d.extend(q)["base"], d.eval_plan(0, q)[0], places=6)
