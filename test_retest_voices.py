import unittest
import retest_voices as d


class TestStudy(unittest.TestCase):
    def test_pair(self):
        for r, h in d.CASES:
            self.assertEqual(d.clue(d.fill(r, h, 0), h), d.clue(d.fill(r, h, 1), h))
            for role in d.ROLES:
                for b in range(2):
                    self.assertEqual(d.decode(r, h, role, d.encode(r, h, role, b)), b)

    def test_independent(self):
        self.assertAlmostEqual(d.panel(0.1, 0)["major"], 0.972)

    def test_copy(self):
        z = d.panel(0.3, 1)
        self.assertAlmostEqual(z["cover"], 1)
        self.assertAlmostEqual(z["major"], 0.7)
