import unittest
import shake_diagnosis as study


class TestStudy(unittest.TestCase):
    def test_actual(self):
        from shake_plateau import saved
        from shake_lab import split

        t = saved("plateau")["traces"][0]
        r, e = study.worst(t)
        self.assertIn(r, split(0)[1])
        self.assertGreater(abs(e), 0)

    def test_reconstruct(self):
        from shake_voices import VOICES

        self.assertEqual(study.TITLE + " " + study.RULE, VOICES["designer"])

    def test_omission(self):
        self.assertEqual(
            study.omit([dict(i=i, stalled=True, gain=int(i == 1)) for i in range(3)]), 0
        )
