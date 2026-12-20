import unittest
import muse_mix as d


class TestStudy(unittest.TestCase):
    def test_cut(self):
        self.assertEqual(d.cross([1, 4], [2, 3]), 0.5)
        self.assertIsNone(d.cross([1, 4], [2, 5]))
        self.assertEqual(d.cross([1, 4], [1, 3]), 0)

    def test_compare(self):
        m, y = d.world("small", 0)
        from muse_admit import outcome

        for r in d.known(m + y):
            t = d.trial(m, y, r, "and")
            u = outcome(m, y, r, "and")
            self.assertEqual(t["normal/base"], u["regular"])
            self.assertEqual(t["diag/always"], u["always"])

    def test_cost(self):
        self.assertEqual(d.mix([1, 5], 0.25), 2)
