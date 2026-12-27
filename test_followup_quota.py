import json
import unittest
import followup_quota as q


class Quota(unittest.TestCase):
    def test_control(self):
        x = [dict(id=i, single=1.0, double=i / 10, now=1.0) for i in reversed(range(8))]
        self.assertEqual(q.choose(x, "now"), [0, 1])
        self.assertAlmostEqual(q.cost(x, [0, 1]), 6.1 / 8)
        self.assertAlmostEqual(q.uniform(x), 0.75 + 0.25 * 0.35)

    def test_dev(self):
        z = list(q.collect(q.load(), True))
        self.assertEqual(len(z), 16)
        self.assertTrue(all(len(q.choose(g, "now")) == 9 for w, d, g in z))
        self.assertTrue(
            all(
                q.cost(g, q.choose(g, "now")) > q.cost(g, q.choose(g, "risk"))
                for w, d, g in z
            )
        )

    def test_hidden(self):
        u = q.lc.shape(q.lc.load(), 2)
        x = [1.0] * 14
        h = [[1.0, 2.0]] * 4
        a = q.run_policy(x, u, h)
        x[10] = 10.0
        b = q.run_policy(x, u, h)
        for k in ["now", "risk", "past", "single"]:
            self.assertEqual(a[k], b[k])
        self.assertNotEqual(a["double"], b["double"])
        x[0] = 9.0
        x[11] = 99.0
        c = q.run_policy(x, u, h)
        for k in ["now", "risk", "past"]:
            self.assertEqual(c[k], b[k])
        x[2] = 7.0
        d = q.run_policy(x, u, h)
        self.assertNotEqual(c["now"], d["now"])
        self.assertEqual(c["risk"], d["risk"])

    def test_exclude_meter_353_tie_on_august_17(self):
        w, z, g = next(a for a in q.collect(q.load(), False) if a[:2] == (6, 5))
        tied = next(x for x in g if x["id"] == 353)
        self.assertAlmostEqual(tied["single"], tied["double"], 14)
        result = q.evaluate([(w, z, g)])[0]
        for k, n in (("now", 11), ("past", 15)):
            self.assertIn(353, result["actions"][k])
            self.assertEqual(result["harms"][k], n)

    def test_replay(self):
        v = q.run()
        self.assertEqual(v, json.loads((q.ROOT / "followup_quota.json").read_text()))
        self.assertEqual(len(v["days"]), 16)
        for d in v["days"]:
            for ids in d["actions"].values():
                self.assertEqual(len(set(ids)), 64)
