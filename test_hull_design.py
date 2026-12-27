import json
import unittest
import hull_design as h


class Designs(unittest.TestCase):
    def test_dev(self):
        source, dev, held = h.read()
        self.assertEqual([len(source), len(dev), len(held)], [8, 2, 12])
        self.assertFalse({k[0] for k, y in held} & {k[0] for k, y in source})
        self.assertEqual(h.designs(source, 2)["emp"], (8, 10))
        self.assertEqual(h.designs(source, 2)["G3"], (8, 10))
        self.assertEqual(h.designs(source, 1)["G1"], (6,))

    def test_budget(self):
        for n in range(1, 6):
            for p in h.designs(h.read()[0], n).values():
                self.assertEqual(n, len(set(p)))
                self.assertTrue(set(p) <= set(range(2, 13, 2)))

    def test_hidden(self):
        a = list(range(14))
        self.assertEqual(h.error(a, (6, 10)), 0)
        a[4] += 200
        self.assertEqual(h.error(a, (6, 10)), 0)
        a[11] += 6
        self.assertEqual(h.error(a, (6, 10)), 1)

    def test_replay(self):
        z = h.run()
        self.assertEqual(len(z["hulls"]), 12)
        self.assertEqual(z, json.loads((h.ROOT / "hull_design.json").read_text()))

    def test_common_grid_limit_distinct_from_per_hull_oracle(self):
        result = h.run()
        audit = result["posthoc_common_grid"]
        self.assertEqual(sum(a["n"] for a in audit), 62)
        for actual, design in zip(audit, result["designs"], strict=True):
            self.assertEqual(actual["indices"], design["H6"])
            self.assertAlmostEqual(actual["gain_over_H6"], 0)
        self.assertTrue(result["summary"]["passed"])
        self.assertFalse(result["summary"]["additional"])
