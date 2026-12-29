import unittest
import example_direction as m


class Study(unittest.TestCase):
    def test_dev(self):
        v = m.design()
        self.assertEqual(len(v), 24)
        for a, b in zip(v[::2], v[1::2], strict=True):
            self.assertEqual(m.practice(a, "blind"), m.practice(b, "blind"))
            self.assertNotEqual(m.practice(a, "example"), m.practice(b, "example"))
            self.assertEqual(m.test(a, "lowest"), m.test(b, "lowest"))
            self.assertNotEqual(m.target(a), m.target(b))
            self.assertNotEqual(m.target(a), m.preview(a))

    def test_hidden(self):
        for g in m.design():
            p = m.test(g, "highest")
            self.assertFalse(any(s in p for s in g["before"]))
            self.assertNotIn("peer", p.lower())
            self.assertNotIn("example", p.lower())

    def test_budget(self):
        seen = []

        def ask(arm, p, menu):
            seen.append(p)
            return ""

        r = m.run(ask)["summary"]
        self.assertEqual(len(seen), 144)
        self.assertIsNone(r["passed"])

    def test_control(self):
        g = m.design()[0]
        self.assertEqual(m.points(g, g["after"][m.target(g)]), 70)
        self.assertEqual(m.points(g, g["after"][m.target(m.design()[1])]), 10)
        self.assertEqual(m.points(g, ""), 0)
        s = m.run(lambda arm, p, menu: menu[0])["summary"]
        self.assertFalse(s["passed"])

    def test_rule(self):
        self.assertTrue(m.accept([9, 9], 7, 144, 360, 360, [1, 1]))
        self.assertFalse(m.accept([9, 9], 6, 180, 360, 360, [1, 1]))
        self.assertFalse(m.accept([10, 10], 9, 143, 400, 400, [2, 1]))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "example_direction.json").read_text().strip()
        )
