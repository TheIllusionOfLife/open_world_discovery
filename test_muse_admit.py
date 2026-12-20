import unittest
import muse_admit as d


class TestStudy(unittest.TestCase):
    def test_ratio(self):
        self.assertFalse(d.accept("ratio", 0.25, 0.5))
        self.assertTrue(d.accept("ratio", 0.1, 0.8))
        self.assertTrue(d.accept("conflict", 0, 0.5))
        self.assertFalse(d.accept("conflict", 0.1, 0.8))

    def test_probe(self):
        self.assertEqual(d.probe(["000", "101"], ["110"], [0, 1, 2]), 1)

    def test_truth(self):
        m, y = d.world("test", 1)
        r = d.known(m + y)[0]
        t = d.outcome(m, y, r, "or")
        self.assertEqual(t["base"], t["conflict"])
