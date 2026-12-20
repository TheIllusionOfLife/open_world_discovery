import unittest
import muse_blind as d


class TestStudy(unittest.TestCase):
    def test_family(self):
        m, y = d.world("blind", 2)
        for op in d.OPS:
            rs = d.novel(m, y, op)
            self.assertEqual(len(rs), len(set(rs)))
            self.assertTrue(all(r[:8] not in d.known(m) for r in rs))

    def test_clean(self):
        m, y = d.world("blind", 0)
        for r in d.known(m + y):
            self.assertFalse(d.trial(m, y, r)["two"][0])

    def test_logic(self):
        self.assertEqual(d.join("0011", "0101", "xor"), "0110")
        self.assertEqual(d.join("0011", "0101", "and"), "0001")
