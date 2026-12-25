import unittest
from itertools import combinations
from math import comb
from statistics import mean

import binder_verification as b
from shake_lab import data


class VerificationTest(unittest.TestCase):
    def test_aggregate_only_day_28_once_per_rounded_mix(self):
        x = (300, 0, 0, 120, 1, 900, 800)
        rows = [(*x, 7, 100), (*x, 28, 4), (300.02, *x[1:], 28, 8)]
        self.assertEqual(b.samples(rows), {x: 6})
        with self.assertRaises(ValueError):
            b.samples([(*x, 28, float("nan"))])

    def test_all_target_mixes_excluded_from_own_source(self):
        points = b.samples(data())
        self.assertEqual(len(points), 416)
        seen = set()
        for family in b.FAMILIES:
            train, pool, test = b.partition(points, family)
            self.assertEqual(len(pool), (len(pool) + len(test)) // 2)
            self.assertTrue(set(pool).isdisjoint(test))
            self.assertEqual(set(train), set(points) - set(pool) - set(test))
            self.assertTrue(all(b.family(x) != family for x in train))
            self.assertEqual({b.family(x) for x in pool + test}, {family})
            self.assertTrue(seen.isdisjoint(pool + test))
            seen.update(pool + test)
        self.assertEqual(seen, set(points))
        with self.assertRaises(ValueError):
            b.partition({}, b.FAMILIES[0])

    def test_predictions_match_known_linear_response(self):
        points = b.samples(data())
        train, pool, _ = b.partition(points, b.FAMILIES[0])
        model = b.predict({x: x[0] * 0.5 + 2 for x in train}, pool)
        for x in pool:
            self.assertEqual(model[x], (round((x[0] * 0.5 + 2) * 10**6),) * 4)

    def test_observation_can_redirect_second_assay(self):
        predictions = {"a": (0, 1, 19, 20), "b": (1, 2, 0, 16), "c": (12, 0, 2, 3)}
        self.assertEqual(b.fixed_pair(predictions), ("a", "b"))
        self.assertEqual(b.second(predictions, "a", 0), "c")
        self.assertEqual(b.second(predictions, "a", 20), "b")
        # All four remain eligible for the final decision, including rule 2.
        p = {"a": (0, 1, 2, 3), "b": (12, 11, 0, 0)}
        self.assertEqual(b.select(p, {"a": 0, "b": 0}, ("a", "b")), 2)
        self.assertEqual(b.select(p, {"a": 1.5, "b": 5.5}, ("a", "b")), 1)

    def test_controls_average_over_pairs_and_keep_true_labels(self):
        p = {"a": (0, 1, 19, 20), "b": (1, 2, 0, 16), "c": (12, 0, 2, 3)}
        truth = {"a": 7, "b": 16, "c": 0}
        counts = b.routes(p, truth)
        self.assertEqual(counts["adaptive"], {1: 1})
        self.assertEqual(counts["fixed"], {3: 1})
        for key, pairs in [
            ("uniform", combinations(p, 2)),
            ("random_second", [("a", "b"), ("a", "c")]),
            ("permuted", [("a", "c"), ("a", "b"), ("a", "c")]),
        ]:
            expected = [b.select(p, truth, pair) for pair in pairs]
            self.assertEqual(counts[key], {i: expected.count(i) for i in set(expected)})

    def test_test_labels_only_change_scores(self):
        points = b.samples(data())
        family = b.FAMILIES[0]
        _, pool, test = b.partition(points, family)
        result = b.fold(points, family)
        changed = b.fold(points | dict.fromkeys(test, 1000), family)
        self.assertEqual(result["selection"], changed["selection"])
        self.assertNotEqual(result["rmse"], changed["rmse"])
        counts = result["selection"]["counts"]["uniform"]
        self.assertEqual(sum(counts.values()), comb(len(pool), 2))
        self.assertAlmostEqual(
            result["rmse"]["uniform"],
            mean(result["rules"][k] for k, n in counts.items() for _ in range(n)),
        )

    def test_all_gates_required_including_strict_wins(self):
        row = dict(
            adaptive=1,
            fixed=1.3,
            uniform=1.4,
            random_second=1.1,
            permuted=1.1,
            ensemble=1.2,
            source=1.2,
            oracle=0.9,
        )
        self.assertTrue(b.summarize([row] * 4)["passed"])
        for key in ("random_second", "permuted", "ensemble", "source"):
            self.assertFalse(b.summarize([row | {key: 1}] * 4)["passed"])
        self.assertFalse(b.summarize([row | {"fixed": 1.19}] * 4)["passed"])
        self.assertFalse(
            b.summarize([row | {"uniform": 1}] * 2 + [row | {"uniform": 2}] * 2)[
                "passed"
            ]
        )
