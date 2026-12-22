import unittest
from after_worlds import worlds, bench, score


class Worlds(unittest.TestCase):
    def test_oracle(self):
        a, b = worlds("dev", 0)
        self.assertEqual(score(a, (0, 1, 2)), 1)
        self.assertLess(score(b, (0, 1, 2)), 1)
        self.assertGreater(bench(a)["adaptive"], bench(a)["fixed"])

    def test_no_lookahead(self):
        rows = [((0, 0, 1), 0, 3), ((0, 1, 1), 1, 1)]
        self.assertEqual(score(rows, (0, 2, 1)), 0.75)
        self.assertEqual(score(rows, (0, 1, 2)), 1)
