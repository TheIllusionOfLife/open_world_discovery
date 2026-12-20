import unittest
import retest_trade as d


class TestStudy(unittest.TestCase):
    def test_mass(self):
        p, w = d.compress(["a", "a", "b"], [0.25, 0.25, 0.5])
        self.assertEqual(dict(zip(p, w)), {"a": 0.5, "b": 0.5})

    def test_oracle(self):
        old = d.known(sum(d.world("audit", 2), []))
        t = d.cards()[0]
        p, w = d.model(old, d.prior(t), 0.25)
        best = d.choose(p, w, d.IDS, 0.05)
        self.assertLessEqual(d.risk(p, w, best, 0.05), d.risk(p, w, None, 0.05) + 1e-12)

    def test_equivalence(self):
        t = d.cards()[3]
        a = d.study("audit", 4, t, False)
        b = d.device("audit", 4, {"none": d.prior(t)}, truth=t["decoder"])
        self.assertAlmostEqual(a["none"][2], b["none"][2])
        self.assertTrue(0 <= a["choose_hint"][0] <= 1)
