import unittest
import after_detect as study


class TestStudy(unittest.TestCase):
    def test_distance(self):
        x = [((0, 1, 0), 0, 2), ((1, 1, 0), 1, 2)]
        self.assertEqual(study.distance(x, x[:1]), 0.5)
        self.assertEqual(study.distance(x, [((1, 1, 0), 0, 1), ((0, 1, 0), 1, 1)]), 0)

    def test_label_free(self):
        x = [((0, 1, 0), 0, 1)]
        self.assertEqual(study.gap(x, [((1, 1, 0), 1, 1)], 0), 0)
