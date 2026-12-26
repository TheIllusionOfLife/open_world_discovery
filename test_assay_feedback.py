import unittest
from itertools import permutations
from statistics import mean
import assay_feedback as f
from assay_advice import learn


class TestFeedback(unittest.TestCase):
    def test_condition_on_counts(self):
        actions = [0, 1, 0, 2]
        rewards = [1, 0, 1, 0]
        scores = [0.2, 0.4, 0.6, 0.9]
        possible = [
            scores[learn([(0, a, r) for a, r in zip(actions, seq)])[0]]
            for seq in permutations(rewards)
        ]
        self.assertAlmostEqual(f.shuffled(actions, rewards, scores), mean(possible))
        self.assertEqual(f.shuffled([1] * 8, [1] * 8, scores), 0.4)

    def test_copy_never_reads_rewards(self):
        self.assertEqual(f.copy_choice([1, 1, 0, 0]), (0, True))
        self.assertEqual(f.copy_choice([2, 3, 3]), (3, False))

    def test_interaction_not_raw_difference(self):
        scores = {
            "guided": {"true": 0.7, "shuffle": 0.64, "copy": 0.76},
            "replay": {"true": 0.65, "shuffle": 0.61, "copy": 0.6},
        }
        result = f.contrast(scores)
        self.assertAlmostEqual(result["alignment"], 0.02)
        self.assertAlmostEqual(result["over_copy"], -0.06)
