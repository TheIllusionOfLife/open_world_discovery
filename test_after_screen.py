import unittest
import after_screen as study


class TestStudy(unittest.TestCase):
    def test_abstain(self):
        a = [((0, 0, 0), 0, 1), ((0, 0, 1), 1, 1)]
        b = [((0, 0, 0), 0, 1), ((0, 1, 0), 1, 1)]
        self.assertEqual(study.screen(a * 6 + b * 2, 0, [1, 1]), (1, 1))
        self.assertEqual(study.screen(a * 8, 0, [1, 1]), (2, 1))
