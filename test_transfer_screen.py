import unittest
import transfer_screen as t


class Study(unittest.TestCase):
    def test_all_bad(self):
        d = t.policy(0, 0.5)
        self.assertAlmostEqual(d["gate"], 0.55 * 0.55**2 + 0.5 * (1 - 0.55**2))

    def test_mix(self):
        self.assertAlmostEqual(t.match(0.25, 0.6), 0.25)
        self.assertAlmostEqual(t.match(0.9, 1), 0.1 / 3)
