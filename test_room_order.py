import json
from pathlib import Path
import unittest

import room_order as ro


class RoomOrder(unittest.TestCase):
    def test_hour_changes_flat_and_bad_input(self):
        self.assertEqual(ro.rises([0.0] * 143 + [1.0]), "0" * 137 + "1")
        self.assertEqual(ro.rises([9.0] * 6 + [8.0] * 138), "0" * 138)
        with self.assertRaises(ValueError):
            ro.rises([1.0] * 143)
        with self.assertRaises(ValueError):
            ro.rises([1.0] * 143 + [float("nan")])

    def test_descriptors_use_later_half_and_modality(self):
        day = dict.fromkeys(ro.SENSORS, 0)
        day.update(T1=0, RH_2=(1 << 69) - 1)
        x = ro.features(day, "T1")
        self.assertEqual(x[0], (69, 69, 69, 69, 69, 0, 0, 0, 0, 0))
        self.assertEqual(x[1], (0, -69, 0, 0, 0, 69, 0, 0, 0, 0))

    def test_tied_winner_not_retrained(self):
        x = [((1,), (2,), (3,))]
        self.assertEqual(ro.fit((2,), x, [(4, 1, 4)], [0], [6]), (2,))
        self.assertEqual(ro.fit((2,), x, [(4, 4, 1)], [0], [6]), (-10,))

    def test_crossed_orders_keep_even_identical_schedules(self):
        warm = [(1,), (-1,)]
        x = [((0,), (1,))] * 3
        y = [(4, 3), (1, 7), (9, 8)]
        self.assertEqual(ro.schedule(warm[0], x, y), (0, 2, 1))
        self.assertEqual(ro.schedule(warm[1], x, y), (1, 0, 2))
        same = [(1, 1)] * 3
        self.assertEqual(ro.schedule(warm[0], x, same), ro.schedule(warm[1], x, same))

    def test_disjoint_winners_and_joint_credit_same_order(self):
        rewards = [(1, 1, 0), (0, 1, 1), (0, 2, 0), (1, 0, 1)]
        self.assertEqual(ro.reversals(rewards), [2])
        self.assertEqual(ro.joint((1, 1, 1, 2), rewards), 1)
        # Each marginal is correct half the time, never both on the same run.
        actions = [(0, 0, 1, 1), (0, 0, 0, 2)]
        self.assertEqual(sum(ro.joint(a, rewards) for a in actions), 0)
        self.assertIsNone(ro.interval([], [0, 0], [0, 0])["pp"])

    def test_development_only_known_schedule_and_temporal_boundary(self):
        days = ro.load()
        self.assertEqual(len(days), 136)
        self.assertEqual(list(days)[8], "2016-01-20")
        self.assertEqual(list(days)[-1], "2016-05-26")
        dev = list(days.values())[:8]
        plans = ro.plan(dev[:7])
        self.assertEqual(plans[0]["order"], (0, 2, 5, 1, 3, 4))
        self.assertEqual(plans[1]["order"], (1, 4, 3, 0, 2, 5))
        self.assertEqual(plans[0]["C"], (2, 2, 2, 5))
        self.assertEqual(plans[0]["B"], (4, 4, 4, 1))
        self.assertEqual(len(plans[0]["A"]), 720)
        self.assertEqual(plans[1]["B"], (4, 5, 4, 5))
        with self.assertRaises(ValueError):
            ro.plan(dev)
        # Withhold untaught room labels everywhere except local calibration.
        for day in dev[:6]:
            for key in ro.HELD:
                del day[key]
        self.assertEqual(plans, ro.plan(dev[:7]))

    def test_development_joint_denominator(self):
        b = ro.block("2016-01-12", list(ro.load().values())[:8])
        self.assertEqual([max(r) - min(r) for r in b["hits"]], [34, 20, 51, 25])
        self.assertEqual(b["reversal_positions"], [2])
        self.assertEqual([p["order_joint_max"] for p in b["histories"]], [1, 0])
        self.assertEqual(
            [p["order_range"] for p in b["histories"]], [[305, 373], [325, 339]]
        )

    def test_full_replay(self):
        evidence = Path("evidence/room_order.json")
        result = ro.run()
        self.assertEqual(len(result["blocks"]), 16)
        self.assertEqual(
            json.loads(json.dumps(result)), json.loads(evidence.read_text())
        )
        for b in result["blocks"]:
            left, right = b["histories"]
            self.assertEqual(left["order"], right["donor"])
            self.assertEqual(right["order"], left["donor"])
            for h in (left, right):
                self.assertEqual(sum(n for _, n in h["solo_action_counts"]), 720)
