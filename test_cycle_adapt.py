import unittest
import cycle_adapt as study


class TestStudy(unittest.TestCase):
    def test_wiring(self):
        self.assertEqual(study.trial("LR", "LR")["gain"], 0.25)
        self.assertEqual(study.trial("LR", "RL")["gain"], -0.25)
        self.assertEqual(study.trial("LL", "LR")["gain"], 0)

    def test_fixed(self):
        self.assertEqual(study.trial("LR", "RR")["gain"], 0)

    def test_exact_decomposition(self):
        for row in study.run().values():
            self.assertAlmostEqual(row["true"], row["pre"] + row["gain"])
