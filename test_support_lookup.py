import unittest
import support_lookup as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual(len(m.fresh()), 24)
        for g in m.fresh():
            self.assertEqual(
                sorted(round(m.value(g, name) * 30) for name, _ in g), [25, 26, 27]
            )
            self.assertAlmostEqual(m.value(g, ""), 0.8)
            self.assertNotIn("6/10", m.lookup(g))
            self.assertEqual(
                m.lookup(g).rsplit("\n", 1)[0], m.prompt(g, "true").rsplit("\n", 1)[0]
            )

    def test_hidden(self):
        self.assertFalse(
            {s for g in m.fresh() for s, n in g} & {s for g in m.design() for s, n in g}
        )
        self.assertEqual(sum(m.best(g) == g[0][0] for g in m.fresh()), 8)

    def test_budget(self):
        calls = []

        def ask(a, p, menu):
            calls.append(a)
            return menu[0]

        r = m.run(ask)
        self.assertEqual(len(calls), 72)
        self.assertFalse(r["summary"]["passed"])
        self.assertEqual(r["summary"]["old"]["optimal"]["choice"], 10)

    def test_control(self):
        def ask(a, p, menu):
            if a == "choice":
                return menu[0]
            return next(
                x.split()[0] for x in p.splitlines() if x.endswith(("6/10", "7/10"))
            )

        self.assertTrue(m.run(ask)["summary"]["passed"])

    def test_rule(self):
        self.assertIsNone(m.run(lambda *args: "")["summary"]["passed"])
        self.assertFalse(m.accept(10, 3, 18, [0.02, 0.02]))
        self.assertFalse(m.accept(10, 2, 18, [0, 0.04]))
        self.assertTrue(m.accept(10, 2, 18, [0.01, 0.02]))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "support_lookup.json").read_text().strip()
        )
