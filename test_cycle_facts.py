import unittest
import cycle_facts as study


class TestStudy(unittest.TestCase):
    def test_tie(self):
        self.assertEqual(study.estimate([], "LL"), 0.75)

    def test_failure(self):
        self.assertEqual(study.estimate([(0, "L", 0), (1, "L", 0)], "RR"), 1)

    def test_success(self):
        self.assertEqual(study.estimate([(0, "L", 1)], "LR"), 0.875)
