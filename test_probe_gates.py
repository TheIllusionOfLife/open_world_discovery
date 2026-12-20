import unittest
import probe_gates as study


class TestStudy(unittest.TestCase):
    def test_truth(self):
        self.assertEqual(study.forecasts("AND", (1, 1, 0, 0)), (1, 0, 0, 0, 0, 0))
        self.assertEqual(sum(study.forecasts("XOR", (1, 0, 0, 0))), 3)

    def test_balance(self):
        for g in study.GATES:
            for i in range(6):
                w = study.menu(g, i)
                self.assertEqual(sum(w["tests"][i % 3]), 3)
                self.assertEqual(len(w["future"]), 13)
                self.assertEqual(len(set(w["inputs"])), 3)
