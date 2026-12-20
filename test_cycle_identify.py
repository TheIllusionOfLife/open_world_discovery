import unittest
import cycle_identify as study


class TestStudy(unittest.TestCase):
    def test_target_can_be_unique_despite_collisions(self):
        self.assertEqual(study.counts([(1, 2), (1, 3), (0, 2)], [(0, 2)], (0,)), (2, 1))

    def test_collisions(self):
        self.assertEqual(study.counts([(1, 2), (1, 3)], [(1, 2)], (0,)), (1, 0))

    def test_complete(self):
        self.assertEqual(study.run()["spread"], (1435, 250))
