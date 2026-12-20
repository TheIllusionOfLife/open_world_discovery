import unittest
import probe_budget as study


class TestStudy(unittest.TestCase):
    def test_joint(self):
        self.assertAlmostEqual(study.joint([0.8, 0.9], False), 0.72)
        self.assertEqual(study.joint([0.8, 0.9], True), 0.8)
        self.assertEqual(study.joint([], True), 1)

    def test_edges(self):
        self.assertEqual(study.net([0.4, 0.6, 0.9, 1], 5, True), [40, 80, 80])
        self.assertEqual(study.net([1] * 4, 25, False), [100, 50, 0])
