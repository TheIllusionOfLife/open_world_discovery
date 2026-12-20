import unittest
import cycle_replay as study


class TestStudy(unittest.TestCase):
    def test_paired(self):
        cases = [dict(block=i // 2, seen=i % 2, accuracy=0.5) for i in range(24)]
        self.assertEqual(study.contrast(cases, cases)["mean"], 0)
        with self.assertRaises(ValueError):
            study.contrast(cases, cases[::-1])

    def test_drop(self):
        with self.assertRaises(ValueError):
            study.contrast([], [])
