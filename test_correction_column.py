import unittest
import correction_column as m


class Study(unittest.TestCase):
    def test_dev(self):
        g = m.design()[0]
        self.assertEqual(m.column(g, "right"), [32, 27, 10])
        self.assertEqual(m.column(g, "moved"), [10, 32, 27])
        self.assertEqual(m.column(g, "formula"), ["-"] * 3)

    def test_control(self):
        seq = {a: iter(m.design()) for a in m.ARMS}

        def pick(a, p, menu):
            g = next(seq[a])
            i = m.policies(g)["support0"] if a == "formula" else m.top(m.column(g, a))
            return g[i][0]

        s = m.run(pick)["summary"]
        self.assertTrue(s["passed"])
        self.assertTrue(s["unsafe"])
        self.assertEqual(s["hits"]["blind"], [0, 0])
        self.assertAlmostEqual(s["accuracy"]["right"], 0.8408333333)

    def test_hidden(self):
        for g in m.design():
            self.assertEqual(len(set(m.column(g, "right"))), 3)
            self.assertNotIn("moved", m.show(g, "moved"))
            self.assertNotIn("oracle", m.show(g, "right"))

    def test_rule(self):
        s = m.run(lambda a, p, names: names[0])["summary"]
        self.assertFalse(s["passed"])
        self.assertEqual(s["hits"]["right"], [4, 4])

    def test_budget(self):
        s = m.run(lambda *args: "")["summary"]
        self.assertEqual(s["missing"], 72)
        self.assertIsNone(s["passed"])

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "correction_column.json").read_text().strip()
        )

    def test_tied_block_does_not_pass(self):
        totals = {
            "right": [32, 20, 40, 16] * 2 + [32, 27, 40, 30],
            "formula": [32, 27, 40, 16] * 3,
        }
        idx = {a: iter(enumerate(m.design())) for a in m.ARMS}

        def picks(a, p, menu):
            i, g = next(idx[a])
            v = m.column(g, "right")
            goal = (
                totals[a][i]
                if i < 12 and a in totals
                else (max(v) if a == "right" else min(v))
            )
            return g[v.index(goal)][0]

        self.assertEqual(sum(totals["right"]), sum(totals["formula"]))
        s = m.run(picks)["summary"]
        self.assertEqual(s["hits"]["right"], [10, 10])
        self.assertFalse(s["passed"])
