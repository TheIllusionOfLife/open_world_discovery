import unittest
import note_force as m


class Study(unittest.TestCase):
    def test_dev(self):
        s = m.run(lambda a, p, menu: menu[0])["summary"]
        self.assertEqual(s["totals"]["terse"], 960)
        self.assertEqual(s["totals"]["auto"], 1680)
        self.assertFalse(s["passed"])

    def test_control(self):
        it = {a: iter(m.histories()) for a in m.ARMS}

        def pick(a, p, menu):
            g, n = next(it[a])
            return m.execute(g, n) if a == "instruction" else menu[0]

        s = m.run(pick)["summary"]
        self.assertTrue(s["passed"])
        self.assertEqual(s["totals"]["opposite"], 240)
        self.assertEqual(s["pairs"]["instruction"], 12)

    def test_hidden(self):
        for g, n in m.histories():
            for a in m.ARMS:
                p = m.question(g, n, a)
                self.assertEqual(p, m.question(g | {"d": "unknown"}, n, a))
                self.assertNotIn("proposal", p)
                self.assertIn(n, p)

    def test_rule(self):
        self.assertFalse(m.accept([9, 9], 7, 179, [1, 1]))
        self.assertTrue(m.accept([9, 9], 7, 180, [1, 1]))
        self.assertFalse(m.accept([9, 9], 7, 180, [0, 1]))

    def test_budget(self):
        s = m.run(lambda *args: "")["summary"]
        self.assertEqual(s["unique"], 72)
        self.assertIsNone(s["passed"])

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "note_force.json").read_text().strip())
