import unittest
import transfer_community as t


class Study(unittest.TestCase):
    def test_oracle(self):
        self.assertAlmostEqual(t.optimal(0), 0.6375)
        self.assertAlmostEqual(t.optimal(1), 0.55 + 0.35 * (0.90 + 0.45) / 4)
        self.assertGreater(t.optimal(6), t.optimal(3))

    def test_budget(self):
        self.assertEqual(t.cost(8, 12), 576)
        self.assertEqual(t.cost(1, 12), 352)
        self.assertEqual(t.cost(8, 1), 312)

    def test_independent_ids(self):
        self.assertEqual(len(t.REPEAT), 4096)
        self.assertFalse(set(t.REPEAT) & set(range(256)))
