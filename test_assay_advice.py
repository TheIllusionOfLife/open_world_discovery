import unittest
from collections import Counter
import assay_advice as a


class AdviceTest(unittest.TestCase):
    def test_no_recipe_overlap(self):
        for color in a.COLORS:
            groups = a.partition(color)
            self.assertEqual(len(groups[2]), 384)
            self.assertGreater(len(groups[-1]), 200)
            self.assertEqual(
                len({row[:10] for g in groups for row in g}), sum(map(len, groups))
            )

    def test_classifier_uses_only_two_readings(self):
        ref, *_ = a.partition("red")
        query = ref[0]
        altered = tuple(v if j in (7, 3) else v + 500 for j, v in enumerate(query))
        f = a.classifier(ref, 3)
        self.assertEqual(f(query), f(altered))
        self.assertIn(f(query), (0, 1))

    def test_replay_balances_actions_and_exploration(self):
        states = [i % 3 for i in range(32)]
        actions = a.assign(states, [0, 1, 2, 3], "x")
        self.assertCountEqual(actions["guided"], actions["replay"])
        self.assertNotEqual(actions["guided"], actions["replay"])
        self.assertEqual(actions["guided"][1::2], actions["solo"][1::2])
        self.assertEqual(actions["guided"][::2], states[::2])

    def test_learning_sees_only_taken_reward(self):
        self.assertEqual(
            a.learn([(1, 2, True), (1, 0, False), (3, 1, True)]), (0, 2, 0, 1)
        )
        self.assertEqual(a.learn([]), (0, 0, 0, 0))

    def test_permutation_preserves_action_counts(self):
        exam = [(j % 4, [False, True, False, False]) for j in range(19)]
        actual = a.exam((1, 2, 3, 0), exam, "seed")
        self.assertEqual(Counter(actual[0]), Counter(actual[1]))
