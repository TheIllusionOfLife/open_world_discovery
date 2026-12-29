import unittest
import mix_contrast as m


class Study(unittest.TestCase):
    def test_rule(self):
        self.assertEqual(m.query([1, 10, 9, -3]), ((1, 3), (1, 2)))
        self.assertEqual(m.query([8, 8, 8]), ((0, 1), (0, 1)))
        self.assertEqual(m.select((0, 1), ([4, 6], [2, 4]), {0: 4, 1: 5}), 0)
        self.assertEqual(m.select((0, 1), ([4, 8], [2, 4]), {0: 4, 1: 5}), 1)

    def test_hidden(self):
        point = ([2, 10], [4, 7])
        for shift in (-100, 0, 100):
            self.assertEqual(m.select((0, 1), point, {0: shift, 1: shift + 3}), 1)
        self.assertEqual(m.rmse([1, 3, 6], [101, 103, 106]), 0)
        self.assertEqual(m.reference("http://dx.doi.org/10.1016/J.A/"), "10.1016/j.a")

    def test_dev(self):
        dev, _ = m.panels()
        self.assertEqual(len(dev), 8)
        s = m.summarize(dev)
        self.assertAlmostEqual(s["scores"]["chosen"], 7.725616, places=5)
        self.assertAlmostEqual(s["gain"]["uniform"], 0.026774, places=5)
        self.assertEqual(s["different"], 3)

    def test_control(self):
        dev, held = m.panels()
        self.assertEqual(len(held), 26)
        self.assertTrue(set(dev).isdisjoint(held))
        keys = [r[:7] for g in [dev, held] for rows in g.values() for r in rows]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(len(r) >= 6 for r in held.values()))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "mix_contrast.json").read_text().strip())

    def test_labels_across_controls(self):
        meta = m.json.loads(
            (m.ROOT.parent / "research/guard/mix-contrast/analysis.json").read_text()
        )
        rows = m.run()["publications"].values()
        union = sum(len(set(row["q"]) | set(row["g"])) for row in rows)
        self.assertEqual(meta["control_union"], union)
        self.assertEqual(
            meta["enumeration_only"], sum(row["pool"] for row in rows) - union
        )
        self.assertEqual((union, meta["enumeration_only"]), (75, 50))
