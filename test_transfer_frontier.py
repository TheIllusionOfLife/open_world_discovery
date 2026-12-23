import unittest
import transfer_frontier as t


class Study(unittest.TestCase):
    def test_support(self):
        for w in (0, 0.1, 1):
            a, b = t.point(w)
            for v in (0, 0.5, 2):
                c, d = t.point(v)
                self.assertGreaterEqual(a + w * b + 1e-10, c + w * d)

    def test_mix(self):
        self.assertAlmostEqual(t.mix((0.9, 0.6), (0.7, 0.8), 0.7), 0.8)

    def test_direction(self):
        self.assertEqual(t.choose([1, 1, 10, 1], 0)[0], 2)
        self.assertEqual(t.choose([1, 1, 10, 1], 1)[1], 200)

    def test_hint_first_tie(self):
        self.assertEqual(t.canonical(2, 3), 3)
        self.assertEqual(t.canonical(3, 3), 0)
        self.assertEqual(t.canonical(3, 0), 3)
