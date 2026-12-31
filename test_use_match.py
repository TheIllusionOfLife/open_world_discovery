import json
from fractions import Fraction
from pathlib import Path
from unittest import TestCase

import use_match as m
import calibration_days as c


def peak(h):
    return tuple(10**6 * (a == h) for a in c.HOURS)


class Match(TestCase):
    def test_pool(self):
        names = [f"Site_{i}" for i in range(11)]
        roles = list(m.assign(names))
        self.assertEqual(roles, list(m.assign(reversed(names))))
        self.assertEqual([v for _, v in roles], ["donor"] * 5 + ["local"] * 6)
        rows = [[k, "", r, *(["0"] * (24 if r == "donor" else 168))] for k, r in roles]
        rows[1] = rows[1][:3] + ["-"]
        stats, sites = m.cohort(rows)
        self.assertEqual(stats["Site"], [5, 6, 4, 6, 4])
        a, b = sites["Site"]
        self.assertEqual(list(a), [roles[i][0] for i in (0, 2, 3, 4)])
        self.assertEqual(list(b), [roles[i][0] for i in range(5, 9)])
        self.assertEqual(m.dates(False)[-1], "2017-04-20")
        rows[3][2] = "local"
        with self.assertRaises(ValueError):
            m.cohort(rows)

    def test_expected_single_draw(self):
        pool = m.pools(["a", "a", "b", ""], ["a", "b", "a", "", "d"])
        self.assertEqual(pool, [[0, 1], [2], [0, 1], [], []])
        weights = m.reuse(pool, 4)
        self.assertEqual(weights, [Fraction(1, 3)] * 3 + [0])
        actions = dict(loss=15, high=15, full=15, fullhigh=15, common=15)
        y = [0] * 11
        y[c.INDEX[17]] = 30
        y[c.INDEX[19]] = 90
        for i in [0, 3]:
            cost = m.expect(actions, [17, 15, 19, 15], y, pool[i], weights)
            self.assertEqual(cost["random"], 30)
            self.assertEqual(cost["match"], 15 if not i else 0)
            self.assertEqual(cost["coverage"], 30 if not i else 0)
            self.assertEqual(cost["permutation"], 40 if not i else 0)
        self.assertEqual(m.reuse([[], []], 2), [0, 0])

    def test_decisions_use_only_history(self):
        p = [peak(11)] * 4
        d = [c.total([peak(17)] * 2), c.total([peak(19)] * 2)]
        actions, draws = m.choices(p, d)
        self.assertEqual(draws, [17, 19])
        self.assertEqual(actions["loss"], 15)
        self.assertEqual(m.choices([peak(19)] * 2 + p[-2:], d)[1], draws)
        self.assertEqual(m.choices([peak(19)] * 4, d)[1], [19, 19])
        with self.assertRaises(ValueError):
            m.choices(p + [peak(15)], d)

    def test_donor_has_one_days_weight(self):
        # Two private days favor hour 19 by 1.5 total; two donor days favor 17 by 2.
        own = tuple(750000 if h == 19 else 0 for h in c.HOURS)
        prior = c.total([peak(17)] * 2)
        actions, draws = m.choices([own] * 4, [prior])
        self.assertEqual(actions["loss"], 19)
        self.assertEqual(draws, [19])

    def test_feasible_and_separate(self):
        teachers = {"ta": ("a", [peak(17)] * 2), "tb": ("b", [peak(19)] * 2)}
        students = {
            "sa": ("a", [peak(11)] * 4 + [peak(17)] * 10),
            "sb": ("b", [peak(11)] * 4 + [peak(19)] * 10),
        }
        r = m.experiment({str(i): (teachers, students) for i in range(6)})
        self.assertEqual(
            r["decision"], dict(matching=True, robust=True, practical=True)
        )
        self.assertEqual(r["means"]["match"], 0)
        self.assertEqual(r["means"]["permutation"], 0.5)
        self.assertEqual(r["budget"]["field_reads"], 48 * 12)
        self.assertIsNone(m.experiment({"a": (teachers, students)})["decision"])

    def test_dev(self):
        r = m.study(True)
        self.assertEqual(r["budget"]["learners"], 109)
        for a, v in dict(
            match=0.034154, permutation=0.039313, random=0.042885, fullhigh=0.033271
        ).items():
            self.assertAlmostEqual(r["means"][a], v, places=6)

    def test_published_intervals(self):
        result = json.loads(Path("evidence/use_match.json").read_text())
        report = Path("research/guard/use-match/report_ja.md").read_text()
        lines = [
            line.split("|") for line in report.splitlines() if line.startswith("|")
        ][3:]
        for a, cells in zip(m.ARMS, lines, strict=True):
            with self.subTest(a=a):
                comparison = result["contrasts"][a]
                low, high = comparison["interval"]
                gain = comparison["gain"]
                wins, ties = comparison["wins"], comparison["ties"]
                losses = len(result["sites"]) - wins - ties
                text = f"{gain:+.6f}［{low:+.6f}, {high:+.6f}］".replace("-", "−")
                self.assertEqual(
                    cells[2:5],
                    [
                        format(result["means"][a], ".6f"),
                        text,
                        f"{wins}・{ties}・{losses}",
                    ],
                )

    def test_replay(self):
        rendered = m.render()
        self.assertEqual(
            rendered.strip(), Path("evidence/use_match.json").read_text().strip()
        )
        self.assertEqual(len(json.loads(rendered)["hours"]), 11)
