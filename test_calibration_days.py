from collections import defaultdict
from fractions import Fraction
import io
import json
from pathlib import Path
from unittest import TestCase

import calibration_days as c


def day(**values):
    return tuple(values.get(f"h{h}", 0) * 10_000 for h in range(1, 24, 2))


DONOR = day(h9=100, h19=99, h17=80)
RECENT = day(h9=94, h19=99, h17=100)
PEAK = day(h19=100)


def witness():
    return c.observe([PEAK] * 2 + [RECENT] * 6, [PEAK] * 10, c.total([DONOR] * 4))


def summary(record, count=6):
    return c.summarize({str(i): [record] * 8 for i in range(count)}, resample=False)


class Days(TestCase):
    def test_role_boundary_and_missingness(self):
        self.assertEqual(c.dates(False)[::10], ["2017-02-06", "2017-02-20"])
        self.assertEqual(c.dates(True)[-1], "2016-02-26")
        ids = [f"Test_{i:02}" for i in range(11)]
        roles = list(c.assign(ids))
        self.assertEqual(roles, list(c.assign(reversed(ids))))
        self.assertEqual([r for _, r in roles], ["donor"] * 2 + ["local"] * 9)
        rows = [
            [name, r, *(["0"] * (24 if r == "donor" else 216))] for name, r in roles
        ]
        rows[2] = [*rows[2][:2], "-"]
        stats, blocks = c.cohort(rows)
        self.assertEqual(stats["Test"]["local"], [9, 8, 8])
        donors, clients = blocks["Test"][0]
        self.assertEqual(list(donors), [name for name, _ in roles[:2]])
        self.assertEqual(list(clients), [name for name, _ in roles[3:]])
        self.assertEqual(len(next(iter(clients.values()))), 18)
        rows[3][1] = "donor"
        with self.assertRaises(ValueError):
            c.cohort(rows)

    def test_packed_values(self):
        ids = [f"Test_{i}" for i in range(5)]
        donor = next(c.assign(ids))[0]
        text = [",".join(["timestamp", *ids])]
        for i, d in enumerate(c.dates(False)):
            for h in range(1, 24, 2):
                readings = [
                    str(1 if (name == donor) == (i < 2) else 50) for name in ids
                ]
                if (i, h) == (19, 23):
                    readings[ids.index(next(x for x in ids if x != donor))] = ""
                text.append(",".join([f"{d} {h:02}:00:00", *readings]))
        rows = list(c.pack(io.StringIO("\n".join(text))))
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0], [donor, "donor"] + ["693147"] * 24)
        self.assertEqual(sum(row[2] == "-" for row in rows), 1)
        self.assertTrue(all(row[2:] in (["-"], ["693147"] * 216) for row in rows[1:]))
        self.assertIsNone(c.reading("-1"))
        self.assertIsNone(c.reading("nan"))
        self.assertEqual(c.reading("0"), 0)

    def test_prior_and_ties(self):
        self.assertEqual(c.total([day(h11=100)]), [0] * 11)
        self.assertEqual(set(c.choose([], [0] * 11).values()), {13, 15})
        self.assertEqual(c.choose([], c.total([DONOR] * 4))["mix"], 9)
        choice = c.choose([RECENT], c.total([DONOR] * 4))
        self.assertEqual(choice["winner"], 9)
        self.assertEqual(choice["mix"], 19)
        self.assertEqual(choice["high"], 17)
        self.assertEqual(choice["loss"], 17)
        with self.assertRaises(ValueError):
            c.observe([PEAK] * 9, [PEAK] * 10, [0] * 11)

    def test_no_feedback_and_all_gates_reachable(self):
        a = witness()
        b = c.observe([PEAK] * 2 + [RECENT] * 6, [day()] * 10, c.total([DONOR] * 4))
        self.assertEqual(a["choices"], b["choices"])
        self.assertEqual(a["choices"]["mix"], [9] + [19] * 8)
        self.assertEqual(a["choices"]["loss"], [15] + [17] * 6 + [19] * 2)
        self.assertEqual(a["choices"]["winner"], [9] * 7 + [19] * 2)
        self.assertEqual(b["hits"], [10] * 11)
        r = summary(a)
        self.assertEqual(r["first"]["private"], 7)
        self.assertEqual(r["first"]["mix"], 1)
        self.assertEqual(r["savings"], dict(gross=6, full=2, shared=5.5, vs_loss=6))
        self.assertEqual(
            r["decision"], dict(primary=True, full=True, shared=True, detail=True)
        )
        self.assertEqual(r["hits"]["mix"], [0] + [480] * 8)
        self.assertEqual(r["matched"]["shared"]["loss"][6], 0.5)
        self.assertIsNone(r["matched"]["full"]["high"][5])
        self.assertIsNone(summary(a, 5)["decision"])

    def test_censoring_and_private_competition(self):
        a = witness()
        a["choices"]["high"][1] = 19
        r = summary(a)
        self.assertEqual(r["first"]["private"], 1)
        self.assertEqual(r["sustained"]["private"], 7)
        self.assertFalse(r["decision"]["primary"])
        self.assertTrue(r["decision"]["detail"])
        a["choices"]["mix"] = [9] * 9
        z = summary(a)
        self.assertIsNone(z["first"]["mix"])
        self.assertTrue(all(v is None for v in z["savings"].values()))
        self.assertFalse(any(z["decision"].values()))

    def test_development_controls(self):
        dev = c.study(True)["evaluation"]
        self.assertEqual(dev["first"]["loss"], 7)
        self.assertEqual(dev["first"]["private"], 5)
        self.assertEqual(dev["first"]["winner"], 5)
        self.assertEqual(dev["first"]["mix"], 5)
        self.assertAlmostEqual(dev["target"], 0.044161497916667)
        self.assertAlmostEqual(dev["detail_gain"], 0.00137099097222)
        self.assertAlmostEqual(dev["matched"]["shared"]["high"][5], 0.002118, places=6)
        self.assertIsNone(dev["decision"])

    def test_decision_table_from_individual_records(self):
        raw = json.loads(Path("evidence/calibration_days.json").read_text())
        analysis = json.loads(
            Path("research/guard/calibration-days/analysis.json").read_text()
        )
        table = json.loads(analysis["day_by_day"])
        rows = defaultdict(list)
        for block in raw["records"]:
            rows[block["site"]].extend(block["students"].values())
        hours = raw["hours"]
        means = {}
        for arm in ("loss", "high", "mix", "winner", "at13", "at15"):
            curve = []
            for n in range(9):
                site_means = []
                for group in rows.values():
                    total = sum(
                        r["regret"][hours.index(r["choices"][arm][n])] for r in group
                    )
                    site_means.append(Fraction(total, len(group) * 10 * 10**6))
                curve.append(sum(site_means) / len(rows))
            means[arm] = curve
            self.assertEqual(
                [float(v) for v in curve], raw["evaluation"]["curves"][arm]
            )
            self.assertEqual([round(float(v), 8) for v in curve], table[arm])
        target = means["loss"][8] + Fraction(2, 1000)
        self.assertEqual(float(target), raw["evaluation"]["target"])
        for arm, curve in means.items():
            hits = [i for i, value in enumerate(curve) if value <= target]
            first = hits[0] if hits else None
            self.assertEqual(first, raw["evaluation"]["first"][arm])
            self.assertEqual(first, json.loads(analysis["initial_days"])[arm])

    def test_replay(self):
        text = c.render()
        self.assertEqual(
            text.strip(), Path("evidence/calibration_days.json").read_text().strip()
        )
        result = json.loads(text)
        self.assertEqual(
            sum(result["evaluation"]["bootstrap"]["savings"].values()), 5000
        )
