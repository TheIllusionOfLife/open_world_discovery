import unittest
import split_select as d


class TestStudy(unittest.TestCase):
    def test_family(self):
        self.assertEqual(len(d.family()), 65)
        self.assertIn("1*D", d.family())

    def test_prob(self):
        self.assertAlmostEqual(sum(d.probs(65, 6)), 1)
        self.assertEqual(d.probs(3, 3), [1, 0, 0])
        self.assertAlmostEqual(d.probs(3, 2)[0], 2 / 3)

    def test_parts(self):
        rs = [
            {"before": 5, "loss": [2], "x": [[0] * 4]},
            {"before": 2, "loss": [4], "x": [[0] * 4]},
        ]
        self.assertEqual(d.evaluate("D", rs), [3, 1.5, 1])
