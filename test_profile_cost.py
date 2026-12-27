import unittest
import json
import profile_cost as c


class Charge(unittest.TestCase):
    def test_budget(self):
        clients = list(range(259))
        a = c.assignments(clients, 74)
        self.assertEqual(len(a), 4)
        self.assertTrue(all(len(set(v)) == 74 for v in a))
        self.assertEqual(len(set().union(*a)), 259)
        self.assertEqual(sum(sum(i in v for v in a) == 2 for i in clients), 37)

    def test_dev(self):
        d = c.load()
        p, x = c.prepare(d, True, 0)
        self.assertEqual(len(x), 12)
        for j in ["teacher", "pool", "matched"]:
            self.assertEqual(len(set(map(tuple, p[j].values()))), 1)
        self.assertCountEqual(p["own"].values(), p["swap"].values())
        self.assertEqual(
            p, c.prepare({k: v for k, v in d.items() if k[0] % 10 <= 2}, True, 0)[0]
        )

    def test_hidden(self):
        d = c.load()
        p, x = c.prepare(d, True, 3)
        alt = {k: (v if len(v) == 24 else [12.0] * 14) for k, v in d.items()}
        self.assertEqual(c.prepare(alt, True, 3)[0], p)
        a = c.deployment(x, p["own"], 3, 0)
        for day, selected in zip(x, a["schedules"], strict=True):
            for i in day:
                if i not in selected:
                    day[i][10] = 999.0
        self.assertEqual(a, c.deployment(x, p["own"], 3, 0))

    def test_replay(self):
        z = c.run()
        self.assertEqual(z, json.loads((c.ROOT / "profile_cost.json").read_text()))
        for g in z["records"]:
            for v in g:
                for p in v.values():
                    self.assertTrue(all(len(set(ids)) == 64 for ids in p["schedules"]))
