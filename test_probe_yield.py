import unittest
import probe_yield as m


class Study(unittest.TestCase):
    def test_dev(self):
        s = m.run(lambda a, p, menu: menu[0])["summary"]
        self.assertEqual(s["hits"]["oracle"], 72)
        self.assertEqual(s["hits"]["support0"], 36)
        self.assertEqual(s["hits"]["rate2"], 48)
        self.assertEqual(s["hits"]["conditional"], 60)
        self.assertEqual(s["hits"]["two"], 72)
        self.assertAlmostEqual(s["acc"]["oracle"], (220 + 31.5) / 300)
        self.assertFalse(s["passed"])

    def test_control(self):
        g = m.design()[0]
        self.assertEqual(m.policies(g)["oracle"], 1)
        self.assertEqual(m.reward(g, -1), 0)
        self.assertEqual(m.reward(g, 1), 21)

    def test_hidden(self):
        self.assertEqual(len(set(map(m.prompt, m.design()))), 72)
        self.assertNotIn("oracle", m.prompt(m.design()[0]))
        self.assertIsNone(m.run(lambda *args: "")["summary"]["passed"])

    def test_budget(self):
        it = iter(m.design())

        def perfect(a, p, menu):
            g = next(it)
            return g[m.policies(g)["oracle"]][0]

        s = m.run(perfect)["summary"]
        self.assertEqual(s["coverage"], 12)
        self.assertTrue(s["passed"])

    def test_rule(self):
        self.assertFalse(m.accept(54, 8, 0.006, [0.01, 0.01]))
        self.assertTrue(m.accept(54, 9, 0.005, [0.01, 0.01]))
        self.assertFalse(m.accept(53, 10, 0.006, [0.01, 0.01]))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "probe_yield.json").read_text().strip())
