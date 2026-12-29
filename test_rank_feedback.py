import unittest
import rank_feedback as m


class Study(unittest.TestCase):
    def test_dev(self):
        rows = m.inputs()
        self.assertEqual(sum(r["flag"] for r in rows), 12)
        self.assertTrue(
            all(
                x["flag"] != y["flag"]
                for x, y in zip(rows[::2], rows[1::2], strict=True)
            )
        )

    def test_hidden(self):
        g = dict(scores=[80, 90, 10], after=["x", "y", "z"])
        self.assertTrue(m.match(g, "lowest", "z"))
        self.assertFalse(m.match(g, "lowest", "y"))
        self.assertEqual(
            m.match(g, "highest", "y"), m.match(g | {"d": "lowest"}, "highest", "y")
        )

    def test_control(self):
        it = {a: iter(m.inputs()) for a in m.ARMS}

        def revise(a, p, menu):
            r = next(it[a])
            return m.execute(r["g"], r["note"]) if a == "check" else r["first"]

        t = m.run(revise)["summary"]
        self.assertTrue(t["passed"])
        self.assertEqual(t["stats"]["check"]["repairs"], 12)
        self.assertAlmostEqual(t["stats"]["middle"]["accuracy"], 7 / 12)

    def test_rule(self):
        self.assertTrue(m.accept(8, 2, 7, 180, [1, 1]))
        self.assertFalse(m.accept(8, 2, 6, 180, [1, 1]))
        self.assertFalse(m.accept(8, 2, 8, 179, [1, 1]))

    def test_budget(self):
        seen = []

        def invalid(a, p, menu):
            seen.append(p)
            return ""

        self.assertIsNone(m.run(invalid)["summary"]["passed"])
        self.assertEqual(len(set(seen)), 72)

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "rank_feedback.json").read_text().strip()
        )

    def test_absence_is_not_a_switch(self):
        items = {a: iter(m.inputs()) for a in m.ARMS}
        first = True

        def ask(a, p, menu):
            nonlocal first
            r = next(items[a])
            if first and a == "check":
                first = False
                return ""
            return r["first"]

        s = m.run(ask)["summary"]
        self.assertEqual(s["missing"], 1)
        self.assertEqual(s["stats"]["check"]["total"], 890)
        self.assertEqual(s["stats"]["check"]["missing"], 1)
        self.assertEqual(s["stats"]["check"]["changed"], 0)
        self.assertEqual(s["stats"]["neutral"]["versus_check"], 0)
        self.assertEqual(s["stats"]["swapped"]["versus_check"], 0)
