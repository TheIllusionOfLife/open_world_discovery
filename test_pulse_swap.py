import unittest
import pulse_swap as study


class TestStudy(unittest.TestCase):
    def test_permutation(self):
        self.assertEqual([study.shift(i) for i in range(8)], [5, 6, 7, 4, 1, 2, 3, 0])

    def test_teacher(self):
        self.assertEqual(len(set(study.note("teacher", i) for i in range(8))), 1)
        self.assertLessEqual(len(study.note("teacher", 0).split()), 24)
