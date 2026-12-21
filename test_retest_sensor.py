import unittest
import retest_sensor as d


class TestStudy(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(d.change(True, 0.1, 1), [0, 0, 0.9])
        self.assertAlmostEqual(d.change(False, 0.1, 0)[1], 0.01)
        self.assertAlmostEqual(d.change(True, 0.1, 0)[1], 0.81)

    def test_cross(self):
        self.assertAlmostEqual(d.cross(5, 1, 4), 0.75)
        self.assertIsNone(d.cross(5, 1, 6))

    def test_failure(self):
        t = d.cell(2, 0.1, 1)
        for a in t.values():
            self.assertEqual(a[:3], [a[0]] * 3)
