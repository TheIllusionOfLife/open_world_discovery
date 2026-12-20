import unittest
import split_pair as d


class TestStudy(unittest.TestCase):
    def test_worlds(self):
        self.assertEqual(len(d.cases()), 10)
        for old, obs in d.cases():
            self.assertEqual(len(d.compat(obs)), 4)
            self.assertIn(old, d.compat(obs))

    def test_trial(self):
        old, obs = d.cases()[0]
        self.assertEqual(d.grade(old, obs, "AC 11000"), "pass")
        self.assertEqual(d.grade(old, obs, "CA 11111"), "same reading")
        self.assertEqual(d.grade(old, obs, "BC 11000"), "contradiction")
        self.assertEqual(d.grade(old, obs, "BA 11000"), "copy")

    def test_strict(self):
        for t in ["AC 11000.", "AA 10000", "answer AC 11000", "AC 1", ""]:
            self.assertIsNone(d.decode(t))

    def test_chance(self):
        self.assertAlmostEqual(d.chance(*d.cases()[0]), (8 + 8 + 12) / 288, places=6)
