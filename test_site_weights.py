import json
import unittest
import site_weights as w


class WeightsTest(unittest.TestCase):
    def test_dev_source(self):
        data = w.load()
        self.assertEqual(len({s for s, m in data}), 12)
        a = w.donor(data)
        self.assertEqual(a[0][0], 0.3542205059)
        self.assertEqual(a[1][3], 0.5590782254)
        self.assertEqual(len(list(w.panels(data, True))), 43)
        self.assertEqual(w.donor({k: v for k, v in data.items() if k[1] < 12}), a)

    def test_hidden(self):
        data = w.load()
        a = w.donor(data)
        *_, rows = next(w.panels(data, True))
        action = w.score(rows, 0, a)["actions"]
        changed = rows[:12] + [(*r[:6], -1, -1) for r in rows[12:]]
        self.assertEqual(action, w.score(changed, 0, a)["actions"])
        other = w.score(rows, 1, a)["actions"]
        self.assertEqual(action["peer"], other["other"])
        for k in ["mean", "solo"]:
            self.assertEqual(action[k], other[k])
        for ids in action.values():
            self.assertEqual(3, len(set(ids)))
            self.assertTrue(set(ids) <= set(range(12, 21)))

    def test_control(self):
        self.assertEqual(w.policy([[1] * 6] * 45, [1] * 6), [12, 13, 14])
        self.assertEqual(w.weights([(1,) * 8] * 12, 0), [0.05] * 6)
        self.assertTrue(w.retain([[0.4] * 4, [0.1] * 4], [0.25, 0.25]))
        self.assertFalse(w.retain([[1] * 4, [1, 1, 0, 1]], [0.25, 0.25]))
        self.assertFalse(w.retain([[1] * 4, [1] * 4], [0.249, 0.249]))

    def test_replay(self):
        measured = w.run()
        self.assertEqual(
            measured, json.loads((w.ROOT / "site_weights.json").read_text())
        )
        self.assertEqual(len(measured["months"]), 24)
