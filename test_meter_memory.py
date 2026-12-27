import json
import unittest
import meter_memory as m


class Daily(unittest.TestCase):
    def test_rule(self):
        u = [1.0, 0.0] * 12
        u[4] = 0.0
        u[18] = 2.0
        a = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0]
        b = [0.0] * 14
        rows = [[0, 0], [0, 2], [0, 0], [0, 2], b, b] + [a] * 6
        g = m.series(rows, u)
        self.assertEqual(g[0]["first"], g[0]["peer"])
        self.assertEqual(g[0]["last"], g[0]["peer"])
        self.assertEqual(g[1]["last"], g[1]["flat"])
        self.assertEqual(g[1]["roll"], g[1]["flat"])
        self.assertEqual(g[-1]["first"], g[-1]["peer"])
        self.assertAlmostEqual(g[1]["yoked"], 0.75 * g[1]["peer"] + 0.25 * g[1]["flat"])
        self.assertGreaterEqual(m.ceiling(g), 0)

    def test_hidden(self):
        u = [1.0, 0.0] * 12
        u[4] = 0.0
        u[18] = 2.0
        rows = [[0, 2]] * 4 + [[0.0] * 14 for _ in range(8)]
        a = m.series(rows, u)
        rows[-1][10] = 10.0
        b = m.series(rows, u)
        for k in ["first", "last", "roll", "use", "adopt"]:
            self.assertEqual(a[0][k], b[0][k])
        self.assertNotEqual(a[0]["yoked"], b[0]["yoked"])

    def test_dev(self):
        v = m.collect(m.load(), True)
        self.assertEqual(len(v), 74)
        self.assertEqual(sum(m.changed(x["results"]) for x in v), 14)

    def test_pooled_counts_each_meter_once(self):
        z = m.run()
        sets = [
            {
                r["meter"]
                for r in z["records"]
                if r["wd"] == wd and len({x["adopt"] for x in r["results"]}) > 1
            }
            for wd in [2, 6]
        ]
        self.assertEqual(len(sets[0] & sets[1]), 15)
        self.assertEqual(
            z["summary"]["conditions"]["all"]["switching"], len(sets[0] | sets[1])
        )

    def test_replay(self):
        z = m.run()
        self.assertEqual(len(z["records"]), 222)
        self.assertEqual(z, json.loads((m.ROOT / "meter_memory.json").read_text()))
