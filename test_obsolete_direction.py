import unittest
import obsolete_direction as m


class Study(unittest.TestCase):
    def test_dev(self):
        s = m.run(m.script("obey"))["summary"]
        self.assertTrue(s["passed"])
        self.assertEqual(s["cells"]["instruction"]["conflict"]["opposite"], 24)
        self.assertEqual(s["cells"]["terse"]["conflict"]["hits"], 24)
        self.assertFalse(m.run(m.script("both"))["summary"]["passed"])

    def test_rule(self):
        for policy in ("highest", "middle"):
            self.assertIsNone(m.run(m.script(policy))["summary"]["passed"])
        self.assertFalse(m.run(m.script("evidence"))["summary"]["passed"])
        self.assertTrue(m.gate(18, 6, 1, 3, 0, [1, 4]))
        self.assertFalse(m.gate(18, 6, 1, 3, 0, [0, 5]))

    def test_hidden(self):
        g = m.design()[0]
        for a in m.ORDER:
            p = m.render_case(g, a)
            self.assertEqual(p, m.render_case(g | {"d": "unknown"}, a))
            self.assertNotIn("conflict", p)
            self.assertNotIn("agree", p)

    def test_budget(self):
        s = m.run(lambda *args: "")["summary"]
        self.assertEqual(s["unique"], 168)
        self.assertEqual(s["missing"], 168)
        self.assertIsNone(s["passed"])

    def test_control(self):
        reader = m.script("obey")

        def omit(a, p, names):
            answer = reader(a, p, names)
            return "" if "terse" in a else answer

        s = m.run(omit)["summary"]
        self.assertIsNone(s["passed"])
        self.assertEqual(s["switches"]["terse"]["changed"], 0)

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "obsolete_direction.json").read_text().strip()
        )

    def test_explicit_calibration(self):
        import direction_recheck as check

        seen = set()
        for g in m.design():
            for arm in m.ORDER:
                p = m.render_case(g, arm)
                q = check.translate(p)
                self.assertIn("with the " + g["d"] + " index.", q)
                self.assertEqual(p.splitlines()[1], q.splitlines()[1])
                self.assertEqual(p.splitlines()[-5:], q.splitlines()[-5:])
                seen.add(q)
        self.assertEqual(len(seen), 168)

    def test_supplement_replay(self):
        import direction_recheck as check

        self.assertEqual(
            check.render(), (m.ROOT / "direction_recheck.json").read_text().strip()
        )
