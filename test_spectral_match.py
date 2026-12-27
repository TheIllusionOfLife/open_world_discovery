import unittest
import json
import spectral_match as m


class Match(unittest.TestCase):
    def test_dev(self):
        d = m.read()
        self.assertEqual(len(d), 77)
        bank = m.bank(d)
        self.assertEqual(len(bank), 34)
        a = [m.choose(x, bank) for k, x in d.items() if k[1] == 0.0508]
        self.assertEqual(sorted(a), [2, 4, 4, 4, 4])

    def test_hidden(self):
        d = m.read()
        b = m.bank(d)
        k, x = next((k, x) for k, x in d.items() if k[1] == 0.0508)
        q = m.choose(x, b)
        y = [v if i in [0, 9] else 1000 + i for i, v in enumerate(x)]
        self.assertEqual(q, m.choose(y, b))
        y[q] = x[q]
        self.assertEqual(m.assess(k, x, b, q)["ids"], m.assess(k, y, b, q)["ids"])
        self.assertNotEqual(m.assess(k, x, b, q)["loss"], m.assess(k, y, b, q)["loss"])

    def test_control(self):
        self.assertAlmostEqual(
            m.interp([m.log(v) for v in m.F], 3, [0, 9]), m.log(m.F[3])
        )
        self.assertEqual(
            m.choose([1] * 10, {k: [v] * 10 for k, v in enumerate(range(8))}), 2
        )
        self.assertFalse(set(m.Q) & set(m.TEST))

    def test_replay(self):
        x = m.run()
        self.assertEqual(len(x["curves"]), 38)
        self.assertEqual(x, json.loads((m.ROOT / "spectral_match.json").read_text()))
        for r in x["curves"]:
            self.assertLessEqual(r["loss"]["oracle"], r["loss"]["ours"] + 1e-10)

    def test_chord_comparisons_are_complete(self):
        z = m.run()["summary"]
        for row in z["chord"]:
            self.assertEqual(set(row), set(z["loss"]))
        self.assertAlmostEqual(z["chord"][0]["matched"], 0)
