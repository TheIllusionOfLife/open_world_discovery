import json
from unittest import TestCase
import pressure_budget as b
import sounding_choice as x


class Ration(TestCase):
    def test_budget(self):
        self.assertEqual(b.allocate([9, 5, 5, 1], 2), [1, 0.5, 0.5, 0])
        self.assertEqual(b.allocate([1, 2], 0), [0, 0])
        self.assertEqual(b.allocate([2, 2, 2.000000000001], 1), [1 / 3] * 3)
        self.assertEqual(b.match([1, 0, 0, 0], [1, 0, 0, 1]), [0.5, 0, 0, 0.5])

    def test_hidden(self):
        s, d, *_ = x.load()
        ref = b.source(s)
        h = d[0][1]
        a = b.priorities(h, ref)
        keep = {p: h[p] for p in (*x.A, x.Q[a[0]])}
        self.assertEqual(b.priorities(keep, ref), a)
        self.assertEqual(a[0], x.decide(x.anchors(h), x.library(s)))

    def test_dev(self):
        s, d, *_ = x.load()
        r, rows = b.evaluate(d, b.source(s))
        self.assertEqual(r["slots"], 95)
        self.assertEqual(r["conflicts"], 90)
        self.assertAlmostEqual(r["gain"]["D"], 0.256026 - 0.176181, 5)
        self.assertAlmostEqual(r["harm"]["V5"], 7)
        self.assertAlmostEqual(r["reduction"]["matched"], 0.116289, 5)
        self.assertAlmostEqual(
            sum(z["weights"]["D"] for z in rows if z["conflict"]), 67
        )

    def test_control(self):
        h = {k: 2 for k in (*x.A, *x.Q, *x.T)}
        self.assertEqual(b.both(h), 0)
        h[200] = 30
        self.assertGreater(b.both(h), x.loss(h, 300))

    def test_rule(self):
        g = {k: 0.03 for k in b.POLICIES if k != "V5"}
        g["none"] = 0.10
        self.assertTrue(b.gate([g, g]))
        self.assertFalse(b.gate([g, {**g, "D": 0}]))

    def test_replay(self):
        self.assertEqual(
            json.loads(json.dumps(b.run())),
            json.loads((x.ROOT / "pressure_budget.json").read_text()),
        )
