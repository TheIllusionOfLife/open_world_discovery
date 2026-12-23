import unittest
import transfer_tag as t


class Study(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(t.win(0.5, 0.5, 1), 0.5)
        self.assertAlmostEqual(t.win(0.8, 0.2, 1), 0.8)
        self.assertAlmostEqual(t.win(0.8, 0.2, 4) + t.win(0.2, 0.8, 4), 1)
