import unittest
from fractions import Fraction as F
from itertools import combinations
from unittest.mock import patch

import calibration_days as c
import local_trial as t


def day(**values):
    return [values.get("h" + str(h), 0) * c.SCALE for h in c.HOURS]


def witness(k=4):
    teachers = {"t1": day(h21=10, h17=9), "t2": day(h23=8)}
    clients = {f"u{i}": [day(h23=1) if i < k else day(h21=1)] * 11 for i in range(8)}
    return (teachers, clients)


class Trial(unittest.TestCase):
    def test_ties_and_increment_above_anchor(self):
        base = day(h11=6, h1=5)
        self.assertEqual(t.menu([base, base]), (15, 13, 13))
        self.assertEqual(t.menu([day(h3=8, h5=7), base]), (3, 5, 5))
        self.assertEqual(t.menu(list(witness()[0].values())), (21, 23, 17))
        self.assertEqual(t.pick(base, (21, 23)), 21)
        self.assertEqual(t.pick(day(h11=10, h23=2), (21, 23)), 23)

    def test_random_subsets_with_ties(self):
        held = [7, 3, 4, 6, 2, 9, 10, 12, 1, 6, 7]
        for x in (day(), day(h7=4, h9=4, h3=4, h11=8, h1=1)):
            for k, n in [(2, 55), (5, 462)]:
                total = sum(
                    held[c.INDEX[max(hs, key=lambda h: x[h // 2])]]
                    for hs in combinations(c.ORDER, k)
                )
                self.assertEqual(t.uniform(x, held, k), F(total, n))

    def test_feasible_decision_and_permutation(self):
        sites = {str(i): [witness()] for i in range(6)}
        s = t.experiment(sites)
        self.assertEqual(
            s["decision"], dict(primary=True, practical=True, complementary=True)
        )
        self.assertEqual(
            s["means"],
            dict(
                trial=0,
                copy=0.5,
                perm=0.5,
                runner=0.5,
                two=1,
                five=1,
                random2=9 / 11,
                random5=6 / 11,
                oracle=0,
            ),
        )
        self.assertEqual(s["counts"]["improved"], 24)
        self.assertEqual(s["counts"]["harmful"], 0)
        self.assertEqual(s["budget"]["field_reads"], 240)
        self.assertEqual(s["contrasts"]["copy"]["drop"], [0.5] * 6)
        other = t.experiment({str(i): [witness(1)] for i in range(6)})
        self.assertEqual(other["means"]["perm"], 14 / 64)

    def test_insufficient_action_support_stops_before_scoring(self):
        for ns, k in ((5, 4), (6, 0), (6, 8)):
            sites = {str(i): [witness(4 if i < 3 else k)] for i in range(ns)}
            with patch("local_trial.score", side_effect=AssertionError):
                self.assertIsNone(t.experiment(sites)["decision"])

    def test_held_profiles_cannot_change_choices_or_daily_oracle(self):
        a, b = witness()
        choices = t.plan(a, b)
        for x in b.values():
            x[1:] = [day(h21=1), day(h23=1)] * 5
        self.assertEqual(t.plan(a, b), choices)
        s = t.experiment({str(i): [(a, b)] for i in range(6)})
        self.assertEqual(s["means"]["oracle"], 0.5)
        self.assertFalse(s["decision"]["primary"])

    def test_assignment_before_complete_case_selection(self):
        rows = []
        for i, (name, role) in enumerate(t.assign([f"S_{j}" for j in range(20)])):
            label = {4: "", 6: "office"}.get(i, "store")
            values = ["-"] if i == 5 else ["0"] * (12 if role == "donor" else 132)
            rows.append([name, label, role, *values])
        stats, sites = t.cohort(reversed(rows))
        self.assertEqual(
            stats["S"], dict(total=20, blank=1, missing=1, unused=8, groups=1)
        )
        a, b = sites["S"][0]
        self.assertEqual(list(a), [x[0] for x in rows[:2]])
        self.assertEqual(list(b), [x[0] for x in rows[7:15]])
        with self.assertRaises(ValueError):
            t.cohort(rows + rows[:1])
        rows[0][2] = "local"
        with self.assertRaises(ValueError):
            t.cohort(rows)

    def test_calendar_and_independent_development_replay(self):
        self.assertEqual(t.dates(False)[-1], "2017-09-19")
        self.assertEqual(t.dates(True)[0], "2016-09-05")
        s = t.study(dev=True)
        self.assertEqual([v["groups"] for v in s["cohort"].values()], [5, 1, 9])
        self.assertEqual(s["counts"]["switch"], 57)
        self.assertEqual(s["counts"]["tie"], 2)
        for k, y in dict(
            trial=0.034873,
            copy=0.036915,
            perm=0.037431,
            runner=0.034931,
            two=0.024605,
            five=0.022522,
            random2=0.038302,
            random5=0.026242,
            oracle=0.032573,
        ).items():
            self.assertAlmostEqual(s["means"][k], y, places=6)


if __name__ == "__main__":
    unittest.main()
