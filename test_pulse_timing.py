import unittest
import pulse_timing as study


class TestStudy(unittest.TestCase):
    def test_lag(self):
        from pulse_once import note
        from pulse_rotate import rotate

        for i in range(8):
            st = {"i": i}
            self.assertEqual(study.late(st, 6), note(st, 5))
            self.assertEqual(study.late(st, 7), "")
            self.assertEqual(study.late(st, 8), rotate(st, 7))

    def test_assignment(self):
        self.assertEqual(study.route([1, 2], [3, 4], [1]), [3, 2])
