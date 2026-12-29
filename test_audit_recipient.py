import unittest
import audit_recipient as m


class Study(unittest.TestCase):
    def test_dev(self):
        groups = m.design()
        self.assertEqual(len(groups), 24)
        self.assertEqual(len({m.prompt(g, "true") for g in groups}), 24)
        self.assertEqual(sum(m.best(g) == g[0][0] for g in groups), 8)

    def test_control(self):
        for g in m.design():
            swapped = m.view(g, "moved")
            self.assertEqual(sorted(swapped), [6, 9, 9])
            self.assertNotEqual(g[swapped.index(6)][0], m.best(g))
            self.assertAlmostEqual(m.value(g, m.best(g)), 28 / 30)
            self.assertAlmostEqual(m.value(g, ""), 0.8)

    def test_budget(self):
        calls = []

        def ask(a, p, menu):
            calls.append((a, p))
            return menu[0]

        result = m.run(ask)
        self.assertEqual(len(calls), 72)
        self.assertFalse(result["summary"]["passed"])
        self.assertEqual(result["summary"]["optimal"]["true"], 8)

    def test_hidden(self):
        g = m.design()[0]
        self.assertNotIn("6/10", m.prompt(g, "blank"))
        self.assertNotIn("9/10", m.prompt(g, "blank"))
        self.assertTrue(all("correct answer" not in m.prompt(g, a) for a in m.ARMS))

    def test_rule(self):
        q = m.run(
            lambda arm, p, menu: next(
                (
                    x
                    for x in menu
                    if x + " " in p
                    and any(
                        t.startswith(x + " ") and "6/10" in t for t in p.splitlines()
                    )
                ),
                menu[0],
            )
        )
        self.assertTrue(q["summary"]["passed"])
        self.assertIsNone(m.run(lambda *args: "")["summary"]["passed"])

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "audit_recipient.json").read_text().strip()
        )
