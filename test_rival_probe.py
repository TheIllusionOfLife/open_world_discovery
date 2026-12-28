import unittest
import json
import rival_probe as p


class Probe(unittest.TestCase):
    def test_rule(self):
        self.assertEqual(p.probes([0] * 21, [5] * 21), [12, 13, 14])
        self.assertFalse(p.prefer([0, 2, 1], [1, 2, 0], [0, 0, 0], range(3)))
        self.assertTrue(p.prefer([2, 1, 1], [1, 2, 0], [0, 0, 0], range(3)))
        rows = [(v, 0, 0, 0, 1, 0, 3 * v, 0) for v in range(-1, 2)]
        model = p.fit(rows, 0)
        self.assertAlmostEqual(model[1], 2.25)
        self.assertAlmostEqual(p.predict(model, rows[-1]), 2.25)

    def test_dev_hidden(self):
        data = p.sw.load()
        model = p.teachers(data)[0]
        cases = list(p.sw.panels(data, True))
        a = [p.assess(rows, 0, model) for *_, rows in cases]
        self.assertEqual(sum(x["adopt"] for x in a), 18)
        rows = cases[0][-1]
        ids = a[0]["ids"]
        alt = [
            (*r[:6], 10000, -1) if i >= 12 and i not in ids else r
            for i, r in enumerate(rows)
        ]
        b = p.assess(alt, 0, model)
        self.assertEqual(b["ids"], ids)
        self.assertEqual(b["adopt"], a[0]["adopt"])
        self.assertNotEqual(b["loss"]["peer"], a[0]["loss"]["peer"])
        self.assertAlmostEqual(b["loss"]["peer"] + b["loss"]["local"], 200)

    def test_control(self):
        self.assertTrue(p.pass_gain([0.4, 0.6]))
        self.assertFalse(p.pass_gain([0, 2]))
        self.assertFalse(p.pass_gain([0.2, 0.6]))

    def test_replay(self):
        result = p.run()
        self.assertEqual(json.loads((p.ROOT / "rival_probe.json").read_text()), result)
        self.assertEqual([x["m"] for x in result["months"]], list(range(36, 48)))
