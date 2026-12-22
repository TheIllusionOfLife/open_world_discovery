import unittest
import after_outside as study


class TestStudy(unittest.TestCase):
    def test_exchange(self):
        data = [((0, 0, 1), 1, 1)]
        self.assertEqual(study.alter(data, 0, "swap")[0][0], (0, 1, 0))
        self.assertEqual(study.alter(data, 0, "left")[0][0], (0, 1, 1))
        for m in study.MODES:
            self.assertEqual(study.alter(study.alter(data, 0, m), 0, m), data)
