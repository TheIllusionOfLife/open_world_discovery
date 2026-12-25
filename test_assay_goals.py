import unittest
import assay_goals as g
from assay_advice import partition
from collections import Counter


class GoalTest(unittest.TestCase):
    def test_measurements_distinct_and_single_reading(self):
        self.assertFalse(set(g.GOALS) & set(g.TESTS))
        ref, _, _, test = partition("red")
        predictor = g.fit(ref)
        for j, col in enumerate(g.TESTS):
            x = test[0]
            altered = [v if i == col else -50 for i, v in enumerate(x)]
            for t in range(4):
                self.assertEqual(predictor(t, j, x), predictor(t, j, altered))

    def test_balanced_practice(self):
        goals, schedules = g.schedule((0, 1, 2, 3), "example")
        self.assertEqual(Counter(goals), dict.fromkeys(range(4), 8))
        self.assertCountEqual(schedules["guided"], schedules["replay"])
        for i, t in enumerate(goals):
            if i // 4 % 2 == 0:
                self.assertEqual(schedules["guided"][i], t)
            else:
                self.assertEqual(len({v[i] for v in schedules.values()}), 1)

    def test_scoring_does_not_treat_goals_as_new_mixes(self):
        m = g.matrix([[[t == a for a in range(4)] for t in range(4)]] * 3)
        self.assertEqual(g.score(m, (0, 1, 2, 3)), 1)
        self.assertEqual(g.score(m, (1,) * 4), 0.25)
        self.assertEqual(g.modal((1, 2, 1, 2)), (1,) * 4)

    def test_frozen_learner_only_sees_action_outcomes(self):
        rows = [[[0] * 4 for _ in range(4)] for _ in range(32)]
        p = g.student(rows, [1] * 32, [2] * 32)
        for r in rows:
            r[1][0] = 1
        self.assertEqual(p, g.student(rows, [1] * 32, [2] * 32))
