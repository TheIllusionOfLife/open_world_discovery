import unittest
import muse_value as d


class TestStudy(unittest.TestCase):
    def test_risk(self):
        self.assertEqual(d.misses(1), 0)
        self.assertEqual(d.misses(2), 0.5)
        self.assertEqual(d.misses(4), 1.25)

    def test_order(self):
        for m in d.menus():
            for a in [None, *m]:
                u, v, w = d.values(m, a)
                self.assertGreaterEqual(u, v)
                self.assertGreaterEqual(v, w)

    def test_no_action(self):
        self.assertAlmostEqual(d.values(d.menus()[0], None)[0], d.misses(8) / 8 * 100)
