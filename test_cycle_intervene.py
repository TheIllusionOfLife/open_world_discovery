import unittest
import cycle_intervene as study


class TestStudy(unittest.TestCase):
    def test_constant(self):
        v = study.effects(["00000", "01111", "10100", "11011"], "L", "LL")
        self.assertEqual(v["true"], v["flip"])
        self.assertEqual(v["true"], v["independent"])

    def test_irrelevant_branch(self):
        self.assertEqual(study.effects(["00000", "01111"], "L", "LR")["true"], 1)

    def test_bad(self):
        with self.assertRaises(ValueError):
            study.effects(["00000"], "L", "XX")

    def test_prediction_keeps_real_state(self):
        self.assertEqual(study.effects(["0000", "1001"], "R", "LR")["flip"], 1)
