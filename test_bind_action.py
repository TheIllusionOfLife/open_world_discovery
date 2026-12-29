import unittest
import bind_action as m


class Study(unittest.TestCase):
    def test_dev(self):
        for g in m.design():
            self.assertEqual(m.reduce_at(g, m.correct(g)), max(g["cuts"]))
            self.assertEqual(m.reduce_at(g, ""), 0)
        self.assertEqual(len(m.design()), 24)

    def test_control(self):
        self.assertEqual(m.rank([10, 13, 9], 0), "middle")
        self.assertEqual(m.rank([10, 13, 9], 1), "highest")
        self.assertEqual(m.rank([10, 13, 9], 2), "lowest")
        self.assertEqual(m.transfer("saved", "highest"), 420)
        self.assertEqual(m.transfer("left", "highest"), 60)
        self.assertEqual(m.transfer("left", ""), 0)

    def test_hidden(self):
        for g in m.design():
            p = m.question(g, "name")
            self.assertTrue(all(x not in p for x in m.NEW))
            self.assertEqual(p.splitlines()[:-1], m.question(g, "op").splitlines()[:-1])

    def test_budget(self):
        calls = []

        def ask(a, p, menu):
            calls.append(p)
            if a == "op":
                return "highest" if "prevented" in p else "lowest"
            return menu[0]

        s = m.run(ask)["summary"]
        self.assertEqual(len(set(calls)), 48)
        self.assertTrue(s["passed"])
        self.assertIsNone(m.run(lambda *args: "")["summary"]["passed"])

    def test_rule(self):
        self.assertFalse(m.accept([10, 10], 15, 900))
        self.assertTrue(m.accept([10, 10], 15, 1080))
        self.assertFalse(m.accept([8, 12], 14, 2000))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "bind_action.json").read_text().strip())
