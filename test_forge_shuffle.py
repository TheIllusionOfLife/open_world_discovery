import unittest
import forge_shuffle as d


class TestStudy(unittest.TestCase):
    def test_permutation(self):
        from random import Random

        z = d.shuffle("C*C-D", Random(5))
        self.assertEqual(z[0], z[2])
        self.assertNotEqual(z[0], z[-1])

    def test_behavior(self):
        rs = [dict(x=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1]], e=[1, 3, 4])]
        a = d.screen(["C", "2*C", "D"], rs, rs)
        self.assertEqual((a["selected"], a["unique"]), ("D", 2))

    def test_recover(self):
        self.assertEqual(d.restore("(S*C) + 0.5"), "(S*C)")
        self.assertEqual(d.restore("S*0.5"), "S*0.5")
