from itertools import product
import json
from unittest import TestCase
import local_offset as m
import pressure_budget as b
import sounding_choice as x


class Offset(TestCase):
    def test_budget(self):
        dates = list(range(300))
        self.assertEqual(len(set(m.pilot(dates))), 48)
        self.assertEqual(m.pilot(list(range(48))), list(range(48)))
        with self.assertRaises(ValueError):
            m.pilot(dates[:47])

    def test_hidden(self):
        s, d, *_ = x.load()
        ref = b.source(s)
        h = d[0][1]
        q, t = m.predict(h, ref)
        visible = {k: h[k] for k in (*x.A, x.Q[q])}
        self.assertEqual(m.predict(visible, ref), (q, t))
        self.assertFalse(m.buy(m.S, 0, m.S))
        self.assertTrue(m.buy(m.S, 1, m.S))

    def test_matched(self):
        matrix = [[0 if i == j else 1 for j in range(6)] for i in range(6)]
        self.assertEqual(m.ranking(matrix), (1, 1))
        self.assertEqual(m.ranking([[1] * 6 for _ in range(6)]), (720, 720))
        self.assertEqual(m.wrong([8, 4, 1, 2, 3, 0], 1), 2.8)

    def test_control(self):
        for r in product([-2.0, 0.0, 3.0], repeat=3):
            points = [(k, v) for k, v in zip([0, 0, 2], r)]
            self.assertAlmostEqual(m.ceiling(points), max(0, sum(r[:2]), sum(r)) / 3)

    def test_rule(self):
        positive = dict(raw=0.005, pooled=0.005, wrong=0.005)
        self.assertTrue(m.gate([positive] * 6, 36))
        self.assertFalse(m.gate([positive] * 6, 37))
        self.assertFalse(
            m.gate(
                [{**positive, "pooled": 0.05}] * 3
                + [{**positive, "pooled": -0.001}] * 3,
                25,
            )
        )

    def test_replay(self):
        report = m.run()
        self.assertEqual(sum(s["pilot"] for s in report["site"]), 288)
        self.assertEqual(
            json.loads(json.dumps(report)),
            json.loads((x.ROOT / "local_offset.json").read_text()),
        )

    def test_frozen_raw_decisions_and_gain(self):
        """Recover the uncorrected #405 policy and contrast from changed decisions."""
        from statistics import fmean

        result = json.loads((x.ROOT / "local_offset.json").read_text())
        deltas = []
        for i, site in enumerate(result["records"]):
            day_gain = []
            for row in site:
                impacts = []
                for p, choices in zip((0.25, 0.75, 1.25), row["buy"], strict=True):
                    raw = row["forecast"] > round(p * 10**10)
                    self.assertEqual(choices[-1], raw)
                    own = row["forecast"] + result["summary"]["offsets"][i] > round(
                        p * 10**10
                    )
                    self.assertEqual(choices[i], own)
                    impacts.append((own - raw) * (row["saving"] - p))
                day_gain.append(fmean(impacts))
            deltas.append(fmean(day_gain))
            self.assertAlmostEqual(deltas[-1], result["site"][i]["gain"]["raw"], 8)
        self.assertAlmostEqual(fmean(deltas), result["summary"]["gain"]["raw"], 8)
        self.assertEqual(sum(v > 0 for v in deltas), 3)
        self.assertLess(fmean(deltas), 0.005)
        self.assertFalse(result["summary"]["passed"])
