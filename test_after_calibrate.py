import unittest
import after_calibrate as study


class TestStudy(unittest.TestCase):
    def test_factorial(self):
        _, keys = study.board(2)
        self.assertEqual(len(keys), 8)
        self.assertEqual(len(set(keys)), 2)
        self.assertTrue(all(study.grade("\n".join(keys), keys)))
        self.assertFalse(any(study.grade("".join(keys), keys)))

    def test_truncation(self):
        self.assertFalse(study.valid(dict(reason="length", seconds=1, limit=2)))
