import json
import unittest
import peer_value as v
import local_check as lc
from statistics import mean


class Contribution(unittest.TestCase):
    def test_dev(self):
        rows = lc.panels(2011)
        results = [v.assess(b) for b in rows]
        for r, b in zip(results, rows, strict=True):
            self.assertEqual(set(r["actions"]["M"]), set(lc.plan(b)[2]))
            self.assertTrue(
                all(
                    len(set(xs)) == 3 and min(xs) >= 12 and max(xs) < 21
                    for xs in r["actions"].values()
                )
            )
            self.assertEqual(
                r["loss"]["uniform"], mean(r["loss"][f"arm{i}"] for i in range(3))
            )
        self.assertEqual(sum(r["changed"]["G"] for r in results), 22)
        for k, want in zip(
            ["A", "M", "G", "E", "original"],
            [84.257, 79.747, 79.684, 79.545, 80.705],
            strict=True,
        ):
            self.assertAlmostEqual(mean(r["loss"][k] for r in results), want, 3)

    def test_hidden(self):
        for b in lc.panels(2011):
            self.assertEqual(
                v.plan(b),
                v.plan([r if i < 12 else (*r[:-1], None) for i, r in enumerate(b)]),
            )

    def test_control(self):
        self.assertEqual([len(v.panels(y)) for y in (2012, 2013)], [169, 158])
        self.assertRaises(ValueError, v.panels, 2014)
        self.assertEqual(v.original(), "(D*T)+(S*C)")

    def test_replay(self):
        self.assertEqual(
            json.loads(json.dumps(v.run())),
            json.loads((lc.ROOT / "peer_value.json").read_text()),
        )
