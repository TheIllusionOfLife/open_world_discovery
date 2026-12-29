import unittest
import rule_prompt as m


class Study(unittest.TestCase):
    def test_dev(self):
        self.assertEqual(len(m.design()), 24)
        r = m.run(lambda arm, p, menu: menu[0])["summary"]
        self.assertEqual(r["hits"]["rate2"], [0, 12])
        self.assertEqual(r["hits"]["support0"], [6, 6])
        self.assertEqual(r["hits"]["two"], [6, 12])
        self.assertAlmostEqual(r["accuracy"]["oracle"], 255.5 / 300)

    def test_budget(self):
        calls = []

        def ask(a, p, menu):
            calls.append(p)
            return ""

        self.assertIsNone(m.run(ask)["summary"]["passed"])
        self.assertEqual(len(set(calls)), 72)

    def test_control(self):
        it = iter(m.design())

        def rule(a, p, menu):
            if a == "rule":
                g = next(it)
                return g[m.policies(g)["oracle"]][0]
            return menu[0]

        self.assertTrue(m.run(rule)["summary"]["passed"])

    def test_hidden(self):
        for g in m.design():
            self.assertEqual(m.prompt(g), m.show(g, "solo"))
            for a in m.ARMS:
                self.assertIn(m.prompt(g).splitlines()[4], m.show(g, a))
                self.assertNotIn("oracle", m.show(g, a))

    def test_rule(self):
        self.assertFalse(m.passes([8, 8], 0.01))
        self.assertTrue(m.passes([8, 9], 0.005))
        self.assertFalse(m.passes([7, 12], 0.02))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "rule_prompt.json").read_text().strip())
