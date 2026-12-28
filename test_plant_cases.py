import itertools
import unittest
from statistics import mean
import plant_cases as pc
from forge_transfer import split


class PlantCases(unittest.TestCase):
    def test_pools_disjoint(self):
        blocks = pc.panels()
        self.assertEqual(len(blocks), 184)
        ids = {r[:-1] for b in blocks for r in b}
        self.assertEqual(len(ids), 8280)
        self.assertTrue(
            ids.isdisjoint({r[:-1] for part in split("power") for r in part})
        )

    def test_routing_sees_only_base_labels(self):
        for rows in pc.panels()[:8]:
            twin = [r if i < 12 else (*r[:-1], 10000 + i) for i, r in enumerate(rows)]
            self.assertEqual(pc.describe(rows), pc.describe(twin))
            self.assertNotEqual(pc.observe(rows)["loss"], pc.observe(twin)["loss"])

    def test_dev_and_unseen_budget(self):
        v = [pc.observe(p) for p in pc.panels()[:8]]
        self.assertEqual(
            [(r["a"], r["b"]) for r in v],
            [(0, 2), (0, 0), (0, 2), (2, 2), (2, 1), (2, 1), (0, 0), (0, 1)],
        )
        self.assertAlmostEqual(v[0]["loss"][2], 94.69, places=2)
        self.assertEqual(pc.neighbors(v[1], v), [])
        self.assertEqual(len(pc.neighbors(v[0], v)), 5)
        self.assertFalse(pc.accept([], []))
        self.assertFalse(pc.accept([1, -1], [0, 1]))
        self.assertTrue(pc.accept([2, -1], [0, 1]))

    def test_matched_rate_is_permutation_mean(self):
        pairs = [(5, True), (-3, True), (-7, False), (0, None)]
        a, b, rate = pc.contrasts(pairs)
        self.assertEqual(a, 0.5)
        self.assertEqual(b, 1.75)
        self.assertAlmostEqual(
            rate, mean((2 - sum(p)) / 4 for p in itertools.combinations((5, -3, -7), 2))
        )
        self.assertEqual(pc.contrasts([(0, None)]), [0, 0, 0])
        self.assertIsNone(pc.constrained([1] * 9, 10))
        self.assertEqual(pc.constrained([1] * 10, 10), 0.5)
        self.assertFalse(pc.passed([1, 1, 1], 4, 10))
        self.assertTrue(pc.passed([0.25] * 3, 5, 5))

    def test_any_held_targets_change_only_evaluation(self):
        src = [pc.observe(p) for p in pc.panels()[:8]]
        r = src[0]
        twin = dict(r, loss=[10, 0, 500], gain=123)
        self.assertEqual(pc.neighbors(r, src), pc.neighbors(twin, src))
