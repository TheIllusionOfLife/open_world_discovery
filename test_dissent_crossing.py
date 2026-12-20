import unittest
import dissent_crossing as d


class TestStudy(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(
            d.scrub("Use coverage. Choose A to win."), "Use coverage. to win."
        )
        self.assertEqual(d.scrub("A new method."), "A new method.")
        old = d.codebook(2)
        new = d.rotate(old)
        self.assertTrue(all(old[k] != new[k] for k in old))

    def test_update(self):
        t = d.schedule("auto", 1, 3)
        self.assertEqual(
            len(set(t["base"] + sum([sum(bs, []) for bs in t["stages"]], []))), 39
        )
        self.assertEqual(len(d.options(d.refresh(t, t["base"], t["stages"][0]))), 3)

    def test_uniform(self):
        self.assertEqual(len(d.PATHS), 27)
        for j in range(3):
            self.assertEqual(sum(p[j] == 1 for p in d.PATHS), 9)

    def test_usage(self):
        with self.assertRaises(ValueError):
            d.audit([], dict(calls=3, tokens=[1, 2]))

    def test_tie_sensitivity_preserves_primary(self):
        t = d.schedule("air", 3, 3)
        original = d.evaluate(t)
        self.assertAlmostEqual(original["first"]["1"]["best"], 92.628076)
        adjusted = d.evaluate(t, d.rounded)
        self.assertNotEqual(
            original["first"]["1"]["best"], adjusted["first"]["1"]["best"]
        )
        self.assertEqual(d.evaluate(t), original)
        self.assertEqual(d.rounded("air", 3)[91][539], d.rounded("air", 3)[91][545])
