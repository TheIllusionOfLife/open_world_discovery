import unittest
from collections import Counter
import cold_probe as c
import sounding_choice as s


class ColdSearch(unittest.TestCase):
    def test_dev(self):
        tr, dev, *_ = s.load()
        book = c.fit(tr)
        self.assertEqual((book.root, book.greedy, book.fixed), (100, 300, (100, 70)))
        self.assertEqual(
            [book.second[100, i] for i in range(8)], [250, 70, 70, 70, 70, 70, 200, 200]
        )
        out = c.assess(book, dev)
        self.assertEqual(out["pairs"]["fixed"], [166, 123, 406])
        self.assertEqual(out["pairs"]["greedy"], [130, 58, 507])
        self.assertAlmostEqual(out["accuracy"]["broken"], 0.47946623229231405)

    def test_budget(self):
        tr, dev, *_ = s.load()
        book = c.fit(tr)

        class Reads(dict):
            def __getitem__(self, k):
                calls.append(k)
                return super().__getitem__(k)

        for d, h in dev[:40]:
            calls = []
            q, r, p = book.choose(Reads(h), book.root)
            self.assertEqual(calls, [q, r])
            self.assertNotEqual(q, r)
            self.assertIn(p, c.Q)

    def test_rule_ties(self):
        h = dict.fromkeys(c.Q, 0)
        a = c.fit([("20100101", h)] * 8)
        self.assertEqual(a.choose(h, a.root), (300, 250, 300))
        self.assertEqual(a.encode(250, 0), 7)
        self.assertEqual(a.choose(dict.fromkeys(c.Q, -1), 300)[2], 300)
        self.assertEqual(c.target(h), 300)

    def test_control(self):
        self.assertEqual(c.broken(Counter({200: 2, 70: 1}), {200: 0, 70: 1}), 1 / 3)
        self.assertEqual(c.broken(Counter({70: 3}), {70: 1}), 1)

    def test_replay(self):
        self.assertEqual(c.render(), (c.ROOT / "cold_probe.json").read_text().strip())

    def test_decision(self):
        summary = c.run()["summary"]
        self.assertEqual(
            summary["missed"], ["fixed_margin", "fixed_sites", "hindsight_margin"]
        )
        self.assertFalse(summary["passed"])
        self.assertAlmostEqual(summary["accuracy"]["search"], 0.59241730)
        self.assertAlmostEqual(summary["posthoc_site_choice_ceiling"], 0.00476491)
