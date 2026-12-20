import unittest
import probe_noise as study


class TestStudy(unittest.TestCase):
    def test_noise(self):
        y = (0, 0, 1, 1, 0, 1)
        self.assertAlmostEqual(study.risk(y, y, 0.5, [1 / 6] * 6), 25)
        self.assertEqual(study.risk(y, y, 0, [1 / 6] * 6), 0)

    def test_switch(self):
        for i in range(12):
            w = study.case(i)
            self.assertEqual(min(w["low"]), w["low"][0])
            self.assertLess(min(w["high"]), w["high"][0])
            self.assertAlmostEqual(sum(w["prior"]), 1)
