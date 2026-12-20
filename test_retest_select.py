import unittest
import retest_select as d


class TestStudy(unittest.TestCase):
    def test_against_trade(self):
        from retest_trade import study

        t = d.cards()[0]
        a = d.panel("same", 0, t)
        for j, v in enumerate(a["prior"]):
            self.assertAlmostEqual(
                v, sum(study("same", 0, t, b)["sensor"][j] for b in [0, 1]) / 2
            )

    def test_gate(self):
        z = {
            "old": [0.1, 0, 0.2],
            "prior": [0.12, 0, 0.1],
            "mid": [0.11, 0, 0.16],
            "pair": [0.1, 0, 0.17],
        }
        self.assertEqual(d.select_control(z), "mid")

    def test_blind(self):
        a = d.cards()[0]
        b = d.cards()[8]
        self.assertEqual(d.arms(a)["prior"], d.arms(b)["prior"])
