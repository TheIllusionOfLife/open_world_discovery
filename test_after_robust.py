import unittest
import after_robust as study


class TestStudy(unittest.TestCase):
    def test_single(self):
        a = [((0, 0, 0), 0, 1), ((0, 0, 1), 1, 1)]
        self.assertEqual(study.stable(a, 0, [1, 2]), (1, 2))
        self.assertEqual(study.stable(2 * a, 0, [1, 2]), (2, 2))

    def test_invariance(self):
        x = study.history(3, 1, 256, 16)
        self.assertEqual(study.stable(x, 0, [1, 1]), study.stable(x[::-1], 0, [1, 1]))
