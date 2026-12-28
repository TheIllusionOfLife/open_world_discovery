import unittest
import conditional_vote as m


class Study(unittest.TestCase):
    def test_dev(self):
        cases = m.cases()
        self.assertEqual([p["start"] for p in cases], list(range(444, 577, 12)))
        self.assertEqual(sum(sum(map(max, p["cells"])) for p in cases), 94)
        for i, p in enumerate(cases):
            self.assertEqual(m.truth(p), [i % 2, 1 - i % 2])
            self.assertTrue(all(min(row) > 0 for row in p["cells"]))

    def test_rule(self):
        self.assertTrue(m.accept(9, 6, 15, 29))
        self.assertFalse(m.accept(9, 7, 15, 29))
        self.assertFalse(m.accept(12, 5, 14, 29))
        self.assertFalse(m.accept(12, 4, 15, 28))

    def test_budget(self):
        calls = []

        def ask(t, a):
            calls.append(t)
            return "01" if len(calls) != 5 else ""

        self.assertEqual(m.run(ask)["summary"], dict(missing=1, passed=None))
        self.assertEqual(len(calls), 144)

    def test_control(self):
        p = m.cases()[0]
        self.assertEqual(p["cells"], [[6, 2], [1, 3]])
        self.assertIn("0 6 2", m.prompt(p, 0, 0, "counts"))
        self.assertIn("0 1 3", m.prompt(p, 0, 0, "swapped"))
        self.assertIn("L=01", m.prompt(p, 1, 1, "raw"))
        self.assertEqual(m.score(p, [[0, 1], [0, 1]])["value"], 18)

    def test_hidden(self):
        z = m.run(lambda *_: "00")["summary"]
        self.assertFalse(z["passed"])
        self.assertEqual(z["counts"]["complete"], 0)
        self.assertEqual(z["counts"]["value"], 144)

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "conditional_vote.json").read_text().strip()
        )
