import unittest
import pulse_after as study


class TestStudy(unittest.TestCase):
    def test_hidden_control(self):
        from pulse_mask import hide
        from pulse_onset import read

        st = read("closed")["states"][1]
        self.assertTrue(hide(st, "").endswith("No powers or prose."))
        self.assertNotIn(st["best"], hide(st, ""))

    def test_delta(self):
        self.assertEqual(
            study.deltas([100, 97, 96, 95, 94, 94, 94, 90, 80, 75]), (10, 5)
        )
