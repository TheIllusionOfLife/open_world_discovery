import json
from unittest import TestCase
from itertools import permutations
import sounding_choice as x
from plant_cases import ROOT


class Sounding(TestCase):
    def test_budget(self):
        self.assertEqual(set(x.A) | set(x.Q) | set(x.T), set(x.P) - {70, 700})
        self.assertEqual(set(x.A) & set(x.T), set())
        self.assertEqual(set(x.Q) & set(x.T), set())
        for q in x.Q:
            allowed = {p: 120 for p in (*x.A, q, *x.T)}
            self.assertEqual(x.loss(allowed, q), 0)
            allowed[250] = 150
            self.assertAlmostEqual(x.loss(allowed, q), 1)

    def test_hidden(self):
        src, dev, *_ = x.load()
        ref = x.library(src)
        h = dict(dev[0][1])
        a = x.decide(x.anchors(h), ref)
        for p in (*x.Q, *x.T):
            h[p] = 5555
        self.assertEqual(x.decide(x.anchors(h), ref), a)
        self.assertEqual(x.slope((0, 0, 0, 0)), 0)

    def test_matched(self):
        y = [(4, 1), (1, 2), (4, 2)]
        actions = [0, 1, 0]
        u, b = x.assign(y, actions)
        v = [sum(z[i] for z, i in zip(y, r)) for r in permutations(actions)]
        self.assertAlmostEqual(sum(u), sum(v) / len(v))
        self.assertEqual(sum(b), min(v))

    def test_dev(self):
        s, d, *_ = x.load()
        self.assertEqual([len(s), len(d)], [1964, 695])
        rec = x.evaluate(d, x.library(s))
        self.assertEqual(sum(r["choice"] for r in rec), 359)
        self.assertAlmostEqual(x.stats(rec)["loss"]["cases"], 2.75855, 5)
        self.assertAlmostEqual(x.stats(rec)["ceiling"], 0.645694724, 7)

    def test_rule(self):
        gains = dict(fixed=0.1, calendar=0.1, matched=0.1, uniform=0.1, slope=0.05)
        self.assertTrue(x.gate(gains, [gains, gains], [0.05, 0.95]))
        self.assertFalse(x.gate(gains, [gains, {**gains, "slope": 0}], [0.05, 0.95]))
        self.assertFalse(x.gate(gains, [gains, gains], [0.04, 0.95]))

    def test_replay(self):
        self.assertEqual(
            json.loads(json.dumps(x.run())),
            json.loads((ROOT / "sounding_choice.json").read_text()),
        )
