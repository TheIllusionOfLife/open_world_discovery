import unittest
import prior_commit as m


class Study(unittest.TestCase):
    def test_dev(self):
        groups = m.histories()
        self.assertEqual(len(groups), 24)
        for i, g in enumerate(groups):
            self.assertEqual(len({tuple(x[:-1]) for x in g["rows"]}), 8)
            self.assertEqual(m.compatible(g), g["active"])
            self.assertNotEqual(g["active"], g["rival"])
            self.assertEqual(len(m.options(g)), 7)
            self.assertEqual(
                [m.apply(menu, g["active"]) for menu in g["future"]], g["answers"]
            )
            if i % 6 == 0:
                self.assertEqual(
                    len({(q["active"], q["rival"]) for q in groups[i : i + 6]}), 6
                )

    def test_hidden(self):
        g = m.histories()[0]
        blind = m.query(g, "", None)
        self.assertEqual(
            blind, m.query(g | dict(active=g["rival"], answers=[]), "", None)
        )
        self.assertNotIn("reed", blind)
        self.assertNotIn("rival", blind)
        self.assertIn("slope+drag", m.query(g, "", "slope+drag"))
        self.assertIn("missing", m.query(g, "", ""))

    def test_budget(self):
        calls = []

        def ask(a, p, menu):
            calls.append((a, p, len(menu)))
            return menu[0]

        v = m.run(ask)
        self.assertEqual(len(calls), 240)
        self.assertEqual([x[2] for x in calls], ([7] * 3 + [3] * 7) * 24)
        self.assertEqual(calls[5][1], calls[7][1])
        self.assertEqual(calls[3][1], calls[9][1])
        self.assertEqual(v["summary"]["conflicts"], 0)

    def test_control(self):
        for rule, expected in (
            ("copy", False),
            ("evidence", False),
            ("vulnerable", True),
            ("boundary", True),
        ):
            s = m.run(m.script(rule))["summary"]
            self.assertEqual(s["passed"], expected)
        self.assertEqual(s["different"], [2, 1, 1, 0])
        s = m.run(m.script("copy"))["summary"]
        self.assertEqual(s["exact_solo"], 24)
        self.assertEqual(s["overwritten_solo"], 24)

    def test_control_invalid(self):
        policy = m.script("vulnerable")

        def ask(a, p, ls):
            answer = policy(a, p, ls)
            return "" if a == "blind" else answer

        s = m.run(ask)["summary"]
        self.assertIsNone(s["passed"])
        self.assertEqual(s["hits"]["late_true"], 0)
        self.assertEqual(s["hits"]["solo"], 0)
        self.assertEqual(s["invalid"]["blind"], 24)
        s = m.run(lambda a, p, ls: ls[int(a == "repeat_wrong")])["summary"]
        self.assertIsNone(s["passed"])
        self.assertGreater(s["conflicts"], 0)

    def test_rule(self):
        h = dict(
            late_wrong=16,
            repeat_wrong=12,
            early_wrong=12,
            solo=18,
            late_true=18,
            repeat_true=20,
        )
        self.assertTrue(m.accept(h, [2, 1, 1, 0]))
        self.assertFalse(m.accept(h, [2, 2, 0, 0]))
        for k, v in dict(
            late_wrong=15,
            repeat_wrong=13,
            early_wrong=13,
            solo=19,
            late_true=17,
            repeat_true=21,
        ).items():
            self.assertFalse(m.accept(h | {k: v}, [2, 1, 1, 0]))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "prior_commit.json").read_text().strip())
