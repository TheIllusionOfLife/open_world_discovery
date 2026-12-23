import unittest
import transfer_translation as t


class Study(unittest.TestCase):
    def test_fit(self):
        m = (2, 0, 3, 1)
        history = [[(int(j == m[i]), 1) for j in range(4)] for i in range(4)]
        self.assertEqual(t.fit(range(4), history), [m])
        self.assertEqual(len(t.fit([], [])), 24)

    def test_failures_count(self):
        self.assertEqual(len(t.fit([1], [[(1, 2), (1, 1), (1, 2), (1, 2)]])), 6)
        self.assertTrue(
            all(p[1] == 1 for p in t.fit([1], [[(1, 2), (1, 1), (1, 2), (1, 2)]]))
        )

    def test_budget_and_score(self):
        self.assertEqual(sorted(n for s, n in t.local(t.Random(1), 2)), [1, 1, 2, 2])
        self.assertEqual(t.score([(2, 1, 3, 0)], [0, 2], [2, 3]), 0.9)
        self.assertAlmostEqual(t.score(t.PERMS, [2], [1]), 0.6375)

    def test_relabel(self):
        self.assertEqual(t.mapping([2, 1, 0, 3], 1), (1, 0, 3, 2))
