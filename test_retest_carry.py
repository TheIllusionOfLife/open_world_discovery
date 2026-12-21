import unittest
import retest_carry as d


class TestStudy(unittest.TestCase):
    def test_order(self):
        self.assertEqual(d.compose("101", "110", "0010"), "001")
        self.assertEqual(d.compose("101", "110", "0100"), "010")

    def test_weight(self):
        old = ["0" * 11, "1" * 11]
        p, w = d.distribution(old, ["0000", "1111"], 0.25)
        self.assertEqual(len(p), 6)
        self.assertAlmostEqual(sum(w), 1)
        self.assertAlmostEqual(sum(w[:2]), 0.75)

    def test_control(self):
        z = d.device("check", 1, d.cards()[0])
        self.assertLessEqual(z["decoder"][2], z["self"][2] + 1e-9)
        self.assertEqual(len(d.cards()), 32)

    def test_blind(self):
        v = d.cards()
        self.assertEqual(set(v[0]["pair"]), set(v[8]["pair"]))
