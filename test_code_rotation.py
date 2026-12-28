import unittest
import code_rotation as m


class Study(unittest.TestCase):
    def test_dev(self):
        p = m.panels()
        self.assertEqual(len(p), 12)
        self.assertFalse(
            {(r["color"], r["start"]) for r in p}
            & {(r["color"], r["start"]) for r in m.h.select()}
        )
        for i, q in enumerate(p):
            bs = m.boards(q, i)
            self.assertEqual(len({b.codes for b in bs}), 6)
            self.assertEqual(len({b.prompt("A").split(" Options:")[0] for b in bs}), 1)
            for b in bs:
                self.assertEqual(b.columns, bs[0].columns)

    def test_control(self):
        p = m.panels()[0]
        bs = m.boards(p, 0)
        constant = m.score(p, bs, [b.codes[0] for b in bs])
        locked = m.score(p, bs, ["01"] * 6)
        self.assertEqual(
            (constant["hit"], constant["swap"], constant["mode"]), (2, 0, 6)
        )
        self.assertEqual(
            (locked["hit"], locked["swap"], locked["other"], locked["opt"]),
            (6, 3, 0, 2),
        )

    def test_rule(self):
        self.assertTrue(m.accept(48, 36, 18, 12))
        self.assertFalse(m.accept(47, 35, 18, 12))
        self.assertFalse(m.accept(48, 37, 18, 12))
        self.assertFalse(m.accept(48, 36, 18, 13))

    def test_budget(self):
        calls = []

        def ask(prompt, arm):
            calls.append((prompt, arm))
            return "01" if len(calls) != 3 else ""

        z = m.run(ask)["summary"]
        self.assertEqual(len(calls), 168)
        self.assertIsNone(z["passed"])
        self.assertEqual(calls[144:146], calls[:2])
        self.assertEqual(z["missing"], 1)
        self.assertEqual([a for _, a in calls[:4]], ["solo", "rule", "rule", "solo"])

    def test_hidden(self):
        s = m.run(lambda p, a: "01")["summary"]
        self.assertFalse(s["passed"])
        self.assertEqual(s["rule"]["swap"], 36)
        self.assertEqual(s["solo"]["opt"], 24)

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "code_rotation.json").read_text().strip()
        )
