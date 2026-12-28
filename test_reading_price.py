import json
from unittest import TestCase
import reading_price as c
import sounding_choice as x
import pressure_budget as b


class Price(TestCase):
    def test_hidden(self):
        s, d, *_ = x.load()
        ref = b.source(s)
        h = d[0][1]
        q, v, u = c.predict(h, ref)
        self.assertEqual(c.predict({p: h[p] for p in (*x.A, x.Q[q])}, ref), (q, v, u))
        self.assertEqual(
            c.decision(0.25, 0.5, 0.25), dict(V5=False, V4=True, blind=False)
        )
        self.assertTrue(c.decision(0.750000001, 0.8, 0.25)["blind"])

    def test_matched(self):
        self.assertEqual(c.tuned([0.5, 0.5, 0.25], [2, -2, 1], [0, 0, 1]), (1 / 3, 0))
        self.assertEqual(
            c.tuned([0.6, 0.5, 0.25], [2, -2, 1], [0, 0, 1]), (2 / 3, 2 / 3)
        )

    def test_dev(self):
        s, d, *_ = x.load()
        z, r = c.evaluate(d, b.source(s))
        self.assertEqual([p["n"] for p in z["prices"]], [667, 262, 107])
        self.assertAlmostEqual(z["regret"], 0.01013, 4)
        self.assertAlmostEqual(z["gain"]["matched"], 0.1123, 4)
        self.assertTrue(c.gate([z, z]))
        self.assertEqual(len(r), 695)

    def test_rule(self):
        z = dict(gain={k: 0.03 for k in c.RIVALS}, regret=0.03, reduction=0.25)
        self.assertTrue(c.gate([z, z]))
        self.assertFalse(c.gate([z, {**z, "regret": 0.031}]))
        self.assertFalse(c.gate([z, {**z, "reduction": 0.249}]))

    def test_replay(self):
        self.assertEqual(
            json.loads(json.dumps(c.run())),
            json.loads((x.ROOT / "reading_price.json").read_text()),
        )

    def test_missing_month(self):
        day = {"day": "20240105", "loss": {"V5": 3, **{k: 4 for k in c.RIVALS}}}
        z = c.calendar([day])
        self.assertEqual(len(z), 24)
        self.assertEqual(z["202503"], {"n": 0, "sums": dict.fromkeys(c.RIVALS, 0)})
        self.assertEqual(z["202401"]["n"], 1)
        self.assertEqual(sum(t["n"] for t in z.values()), 1)
        self.assertEqual(z["202401"]["sums"]["V4"], 1)
