import unittest
import split_safe as d


class TestStudy(unittest.TestCase):
    def test_partition(self):
        p = sum(d.pools(next(d.panels())[1]), [])
        for group, q in d.designs(p, "adaptive").items():
            self.assertEqual(sorted(sum(group, ())), sorted(p))
            self.assertEqual(len(q), 3)

    def test_count(self):
        p = sum(d.pools(next(d.panels())[1]), [])
        a = set(d.designs(p, "single"))
        b = set(d.designs(p, "fixed"))
        c = set(d.designs(p, "adaptive"))
        self.assertTrue(a <= b <= c)

    def test_tie(self):
        self.assertNotEqual(d.risks((("AB", "ABC"),), 0), d.risks((("AB", "ABC"),), 1))
