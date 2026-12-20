import unittest
import shake_holdout as study


class TestStudy(unittest.TestCase):
    def test_rule(self):
        self.assertTrue(study.gate([0.06] * 8, [0.06] * 8, [0, 1, 2, 3, 4]))
        self.assertFalse(
            study.gate([0.4, 0, 0, 0, 0, 0.4, 0.4, 0.4], [0.1] * 8, [0, 1, 2, 3, 4])
        )
        self.assertFalse(study.gate([0.04] * 8, [0.08] * 8, [0, 1, 2, 3, 4]))

    def test_isolated(self):
        from shake_lab import split, mix

        keys = {mix(x) for x in split(0)[2]}
        for i in range(8):
            self.assertEqual({mix(x) for x in split(i)[2]}, keys)

    def test_undefined(self):
        self.assertTrue(study.score(0, "0/0")[1])
