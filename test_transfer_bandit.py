import unittest
import transfer_bandit as t


class Study(unittest.TestCase):
    def test_sparse(self):
        x = [(0, 1, 0), (0, 2, 0), (0, 3, 0)]
        self.assertEqual(t.estimate([(x[0], 1), (x[1], 0)]), {x[0]: 2 / 3, x[1]: 1 / 3})

    def test_policy(self):
        self.assertEqual(t.greedy([(0, 1), (1, 0)], t.Random(0)), 0)
