import unittest
import cycle_transfer as study


class TestStudy(unittest.TestCase):
    def test_symmetric(self):
        for f in study.FAMILIES:
            x = list(study.inputs(f))
            self.assertEqual(len(x), 8)
            self.assertEqual(sum(y for _, y in x), 4)

    def test_true_only(self):
        self.assertEqual(study.score("LR", [(0, "L"), (1, "R")]), (1, 0.75))

    def test_invalid(self):
        self.assertEqual(study.score("LR", [(0, None), (1, None)]), (0.75, 0.75))
