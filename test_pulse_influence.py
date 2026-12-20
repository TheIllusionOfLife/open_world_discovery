import unittest
import pulse_influence as study


class TestStudy(unittest.TestCase):
    def test_shared_rows(self):
        table = study.pack((1, 2, 3), ("a", "b", "a"))
        self.assertEqual(study.rmse(table, [0, 0]), 2.236068)
        self.assertEqual(study.rmse(table, [1]), 2)

    def test_drop(self):
        self.assertEqual(study.omit([1, 2, 3]), [2.5, 2, 1.5])

    def test_paired(self):
        a = study.analyze("rotate", "rotate", 4)
        self.assertEqual(a["without_group"], [0, 0])
        self.assertEqual(a["resampled"], [0, 0])
