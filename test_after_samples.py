import unittest
import after_samples as study


class TestStudy(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(study.change([], 0, (1, 2)), (1, 2))

    def test_unique(self):
        self.assertEqual(len(study.inputs()), 11)

    def test_repeat(self):
        self.assertEqual(study.history(1, 1, 0, 4), study.history(1, 1, 0, 16)[:4])
