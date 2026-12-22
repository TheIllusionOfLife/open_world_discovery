import unittest
import transfer_denominator as t


class Study(unittest.TestCase):
    def test_mass(self):
        for g in range(3):
            for f in range(3):
                self.assertAlmostEqual(sum(t.distribution(g, f).values()), 1)

    def test_counts(self):
        self.assertEqual(t.counts([(0, 1), (1, 0), (1, 1)]), ((1, 1, 0), (0, 1, 0)))

    def test_wrong_favorite(self):
        self.assertEqual(t.distribution(0, 1).get(((12, 0, 0), (0, 0, 0)), 0), 0)
