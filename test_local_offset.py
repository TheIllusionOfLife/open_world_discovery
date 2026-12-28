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
