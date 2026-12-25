import unittest
from assay_spectrum import OFFSETS, GOALS, profiles, policies, trial, score, split


class TestSpectra(unittest.TestCase):
    def test_disjoint_spectra_and_target(self):
        self.assertEqual(len(profiles()), 72)
        self.assertEqual(list(map(len, split())), [16, 16, 24, 16])
        for t in GOALS:
            for s in GOALS:
                if t != s:
                    self.assertNotIn(t, [s + d for d in OFFSETS])

    def test_held_band_cannot_change_training(self):
        _, teacher, train, _ = split()
        for t in GOALS:

            def flip(rows):
                return [
                    tuple(1 - v if j == t else v for j, v in enumerate(r)) for r in rows
                ]

            self.assertEqual(
                trial(teacher, train[:4], t, 7),
                trial(flip(teacher), flip(train[:4]), t, 7),
            )

    def test_policy_only_a_relative_index(self):
        _, teacher, train, _ = split()
        choices = policies(teacher, train[:4], 5, 0)
        self.assertEqual(set(choices), {"guided", "solo", "shift1", "shift2", "shift3"})
        for a in choices.values():
            self.assertIn(a, range(4))

    def test_probe_high_low(self):
        x = [0] * 11
        x[1] = 1
        self.assertEqual(score([x], 2, 1), 0)
        self.assertEqual(score([x], 2, 2), 1)
