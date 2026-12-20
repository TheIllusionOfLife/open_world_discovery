import unittest
import pulse_rotate as study


class TestStudy(unittest.TestCase):
    def test_balanced(self):
        from pulse_novelty import CARDS
        from pulse_repeat import repeat

        seq = [study.rotate({"i": i}, 7) for i in range(8)]
        self.assertCountEqual(seq, list(CARDS) * 2)
        for i, x in enumerate(seq):
            self.assertNotEqual(x, repeat({"i": i}, 7))
            self.assertEqual(study.rotate({"i": i}, 8), "")
