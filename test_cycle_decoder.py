import unittest
import cycle_decoder as study


class TestStudy(unittest.TestCase):
    def test_no_test_labels(self):
        train = [(0, 1, 0, 0), (0, 0, 0, 1)]
        self.assertEqual(study.decode(train, [(0, 1, 1, 0)]), [(0, 0, 0, 0)])
        self.assertEqual(study.decode(train, [(0, 1, 1, 1)]), [(0, 0, 0, 1)])

    def test_unseen(self):
        self.assertEqual(study.decode([(0, 1, 1, 1)], [(1, 0, 0, 0)]), [(1, 1, 1, 0)])

    def test_first(self):
        self.assertEqual(
            study.first([(0, 1, 1, 1), (1, 0, 0, 0)], [(0, 0, 0, 1), (1, 1, 1, 0)]), 1
        )
