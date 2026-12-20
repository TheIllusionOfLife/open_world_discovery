import unittest
import split_translate as d


class TestStudy(unittest.TestCase):
    def test_names(self):
        for h, o in d.worlds():
            a, b = d.names(h, o)
            p = d.evidence(h, o)[1]
            self.assertEqual(p[d.L.index(a)], "0")
            self.assertEqual(p[d.L.index(b)], "1")
            self.assertAlmostEqual(d.rate(h, o, a), 0.75)
            self.assertLess(d.rate(h, o, b), d.rate(h, o, a))

    def test_unspecified(self):
        for h, o in d.worlds():
            self.assertAlmostEqual(d.rate(h, o, None), 3 / 8)
