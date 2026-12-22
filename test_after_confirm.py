import unittest
import after_confirm as study


class TestStudy(unittest.TestCase):
    def test_disagreement(self):
        a = [((0, 0, 0), 0, 1), ((0, 0, 1), 1, 1)]
        b = [((0, 0, 0), 0, 1), ((0, 1, 0), 1, 1)]
        self.assertEqual(study.confirm(a + b, 0, [1, 1]), (1, 1))
        self.assertEqual(study.confirm(a + a, 0, [1, 1]), (2, 1))

    def test_joint(self):
        self.assertFalse(
            study.accept({"delta": 0.04, "harm": 0.04}, {"delta": 0.02, "harm": 0})
        )
