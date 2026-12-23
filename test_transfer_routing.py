import unittest
import transfer_routing as t


class Study(unittest.TestCase):
    def test_switch(self):
        self.assertFalse(t.pool([(0, 1)] * 12))
        self.assertTrue(t.pool([(1, 0)] + [(0, 1)] * 11))

    def test_pair(self):
        z = t.cohort(1)
        self.assertAlmostEqual(z[0]["omit"], z[1]["omit"])
