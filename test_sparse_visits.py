import json
import unittest
import sparse_visits as s


class Visits(unittest.TestCase):
    def test_hidden(self):
        u = s.lc.shape(s.lc.load(), 2)
        days = s.split(s.load(), True, 2)
        for k in s.ARMS:
            a = s.sim(days, u, 2, k)
            alt = [{i: list(x) for i, x in d.items()} for d in days]
            for d, step in zip(alt, a, strict=True):
                for i, x in d.items():
                    if i not in step["ids"]:
                        x[10] = 999.0
            self.assertEqual(a, s.sim(alt, u, 2, k))
            for d in alt:
                for x in d.values():
                    x[7] = 999.0
            self.assertEqual(
                [v["ids"] for v in a], [v["ids"] for v in s.sim(alt, u, 2, k)]
            )

    def test_budget(self):
        u = s.lc.shape(s.lc.load(), 2)
        d = s.split(s.load(), True, 2)
        v = {k: s.sim(d, u, 2, k) for k in s.ARMS}
        for k, g in v.items():
            self.assertTrue(all(len(set(r["ids"])) == 9 for r in g))
            self.assertEqual(len(set().union(*(set(r["ids"]) for r in g[:5]))), 37)
            if k != "rotate":
                self.assertEqual(g[:5], v["adapt"][:5])
        self.assertEqual(v["adapt"][5], v["fifth"][5])
        self.assertTrue(all(r["ids"] == v["fifth"][5]["ids"] for r in v["fifth"][5:]))

    def test_rule(self):
        self.assertTrue(s.passes([0.005, 0.005], [0.005] * 12 + [0.0] * 4))
        self.assertFalse(s.passes([0.01, 0.01], [0.01] * 11 + [0.0] * 5))
        self.assertFalse(s.passes([0.02, 0], [0.01] * 16))

    def test_replay(self):
        z = s.run()
        summary = z["summary"]
        self.assertNotIn("passed", summary["arms"]["adapt"])
        for k in s.ARMS[1:]:
            self.assertAlmostEqual(
                summary["arms"][k]["mean_gain"],
                summary["arms"][k]["loss"] - summary["arms"]["adapt"]["loss"],
            )
        self.assertTrue(summary["primary"])
        self.assertFalse(summary["continuing"])
        self.assertEqual(z, json.loads((s.ROOT / "sparse_visits.json").read_text()))
