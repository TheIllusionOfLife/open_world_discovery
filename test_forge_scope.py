import unittest
import forge_scope as d


class TestStudy(unittest.TestCase):
    def test_families(self):
        self.assertEqual(len(d.laws()), 14)
        self.assertEqual(len(set(d.laws())), 14)

    def test_rates(self):
        a = d.evaluate([1, 11, 13, 15], 0)
        self.assertEqual(a["known"], 1)
        self.assertEqual(a["reject"], 0)
        self.assertAlmostEqual(sum(d.flips(0.1)), 1)

    def test_unknown(self):
        self.assertTrue(all(t in (0, 1) for law in d.laws() for t in law))
