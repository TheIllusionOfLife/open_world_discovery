import unittest
import after_second as study


class TestStudy(unittest.TestCase):
    def test_observation(self):
        r, t, _ = study.case(study.SPLIT, 0, 0)
        a, b, c = t
        x = study.measure(r, a, [b, b, c])
        self.assertEqual(x["true"], 1)
        self.assertEqual(x["swap"], 0.5)
        self.assertLess(x["pre"], 1)

    def test_incomplete(self):
        r, t, _ = study.case(study.SPLIT, 1, 1)
        x = study.measure(r, None, [None] * 3)
        self.assertEqual(x["true"], 0.5)
        self.assertFalse(x["switch"])
