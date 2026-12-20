import unittest
import lens_sample as study


class TestStudy(unittest.TestCase):
    def test_draw(self):
        for i in range(12):
            a = study.pick(i)
            self.assertEqual(a, study.pick(i))
            self.assertEqual(len(set(a)), 4)
            self.assertTrue(set(a) <= set(range(81)))
