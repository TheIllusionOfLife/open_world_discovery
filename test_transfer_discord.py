import unittest
import transfer_discord as t


class Study(unittest.TestCase):
    def test_rotation(self):
        self.assertEqual(t.score(3, 3, 0), 0.9)
        self.assertEqual(t.score(3, 3, 1), 0.55)
        self.assertEqual(t.score(0, 3, 1), 0.9)

    def test_perfect_source(self):
        q = [0.55, 0.55, 0.9, 0.55]
        p = [2, 3, 1, 0]
        d = t.compare([(p, [(3, 2, 0, 1)])], [(q, 2)])
        self.assertAlmostEqual(d["two"], 0.8125)
        self.assertAlmostEqual(d["exception"], 0.55)
        self.assertAlmostEqual(d["ideal_two"], 0.8125)

    def test_bad_mapping(self):
        q = [0.9, 0.55, 0.55, 0.55]
        d = t.compare([([1, 0, 2, 3], [(0, 1, 2, 3)])], [(q, 0)])
        self.assertAlmostEqual(d["ordinary"], 0.55)
        self.assertAlmostEqual(d["exception"], 0.55 + 0.35 / 3)
        self.assertGreater(d["ideal_two"], d["two"])

    def test_exact_oracle(self):
        # With no observations the lowest ID always wins, uniform best.
        self.assertAlmostEqual(t.exact_hit(0), 0.25)
        # One trial ties go to the lowest index.
        from itertools import product
        from math import prod

        expected = 0
        for g in range(4):
            for bits in product((0, 1), repeat=4):
                p = [0.9 if i == g else 0.55 for i in range(4)]
                if bits.index(max(bits)) == g:
                    expected += prod(x if b else 1 - x for b, x in zip(bits, p)) / 4
        self.assertAlmostEqual(t.exact_hit(1), expected)
