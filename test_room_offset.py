import json
import unittest
import room_offset as o


class Offset(unittest.TestCase):
    def test_control(self):
        self.assertEqual(len(o.TRIPLES), 84)
        self.assertEqual(o.select([(1,) * 6] * 48), (0, 1, 2))
        self.assertTrue(o.good([0.01, 0.01], 0))
        self.assertFalse(o.good([0, 0.5], 1))
        self.assertFalse(o.good([0.09, 0.09], 1))

    def test_dev(self):
        d = o.load()
        self.assertEqual(len(d), 136)
        self.assertEqual(o.source(d[:8]), o.source(d))
        for i in range(8, 16):
            self.assertEqual(
                o.select([r[:6] for r in o.panel(d, i, 0)]),
                o.select([r[:6] for r in o.panel(d, i, 1)]),
            )
        a = o.sample(d, 8)
        self.assertAlmostEqual(sum(r["loss"][0]["cal"] for r in a) / 16, 0.53264, 5)

    def test_hidden(self):
        d = o.load()
        x = o.panel(d, 8, 0)
        ids = o.select([r[:6] for r in x])
        model = o.source(d)[0]
        base = o.assess(x, 0, model, ids)
        for j in set(range(9)) - set(ids):
            x[j] = (*x[j][:6], 500, 500)
        other = o.assess(x, 0, model, ids)
        self.assertNotEqual(other.pop("random"), base.pop("random"))
        self.assertEqual(base, other)
        shifted = o.assess(x, 0, [model[0] + 3, *model[1:]], ids)
        self.assertAlmostEqual(shifted["cal"], base["cal"])

    def test_replay(self):
        r = o.run()
        self.assertEqual(r, json.loads((o.ROOT / "room_offset.json").read_text()))
        self.assertEqual(len(r["records"]), 240)
