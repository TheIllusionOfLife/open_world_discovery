import json
import unittest
import visit_reserve as r


class Reserve(unittest.TestCase):
    def test_dev(self):
        data = r.load()
        a = r.trial(data, True, 1, 0)
        self.assertEqual(a["reserve"]["seen"], 37)
        for k in ("random", "reserve"):
            self.assertEqual(a[k]["schedule"][:5], a["adapt"]["schedule"][:5])
            self.assertTrue(all(len(set(x)) == 9 for x in a[k]["schedule"]))

    def test_hidden(self):
        data = r.load()
        u = r.lc.shape(data, 1)
        days = r.s.split(data, True, 1)
        result = r.visits(days, u, 1, 1, "reserve")
        alt = [{k: list(v) for k, v in d.items()} for d in days]
        for day, ids in zip(alt, result[1], strict=True):
            for i, x in day.items():
                if i not in ids:
                    x[10] = 99.0
        self.assertEqual(r.visits(alt, u, 1, 1, "reserve"), result)

    def test_rule(self):
        self.assertTrue(r.gate([0.03, 0.07], [0.001, 0.009], 0.002))
        self.assertFalse(r.gate([0.01, 0.08], [0.02, 0.01], 0))
        self.assertFalse(r.gate([0.03, 0.08], [0.01, 0], 0))
        self.assertFalse(r.gate([0.05, 0.05], [0.02, 0.01], 0.0021))

    def test_replay(self):
        x = r.run()
        self.assertEqual(x, json.loads((r.ROOT / "visit_reserve.json").read_text()))
        for day in x["records"]:
            for trial in day:
                self.assertEqual(trial["reserve"]["seen"], 259)
                for arm in trial.values():
                    self.assertTrue(all(len(set(v)) == 64 for v in arm["schedule"]))
