import unittest
import transfer_paired as t


class Study(unittest.TestCase):
    def test_difference(self):
        self.assertAlmostEqual(t.orient(1, 0, 0, 1, False, 1), 1)
        self.assertAlmostEqual(t.orient(0.5, 0.5, 0.5, 0.5, True, 3), 0.5)
