import unittest
import retest_inspect as d


class TestStudy(unittest.TestCase):
    def test_prior(self):
        a = d.prior(d.cards()[0])
        self.assertEqual(len(a), 12)
        self.assertEqual(sum(r in d.cards()[0]["pair"] for r in a), 6)

    def test_check(self):
        for t in d.cards():
            for r in d.prior(t):
                for q in range(4):
                    v = d.select(t, q, r[q])
                    self.assertIn(r, v)
                    self.assertTrue(all(a[q] == r[q] for a in v))

    def test_mix(self):
        self.assertEqual(d.blend({"a": [1, 1, 1]}, {"a": [0, 0, 0]}, 0.25)["a"], 0.75)
