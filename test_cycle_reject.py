import unittest
import cycle_reject as study


class TestStudy(unittest.TestCase):
    def test_different_states(self):
        self.assertFalse(study.conflict([(0, "L", 0), (1, "R", 0)]))

    def test_pair(self):
        self.assertTrue(study.conflict([(1, "L", 0), (1, "R", 0)]))

    def test_flip(self):
        x = [(0, "L", 1), (1, "R", 0)]
        self.assertEqual(study.mirror(study.mirror(x)), x)
