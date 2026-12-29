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

    def test_convention_breakdown(self):
        import json
        from collections import Counter

        s = json.loads(m.render())["summary"]
        a, b = [s["by_mode"][k] for k in ("saved", "left")]
        for x, expected in [(a, (0.50805556, 0.585)), (b, (0.57777778, 0.56916667))]:
            for arm, v in zip(("op", "name"), expected, strict=True):
                self.assertAlmostEqual(x["immediate"][arm], v)
                self.assertEqual(sum(x["position"][arm].values()), 12)
        for k in ("missing", "rescues", "harms"):
            self.assertEqual(a[k] + b[k], s[k])
        for arm in ("op", "name"):
            self.assertEqual(
                Counter(a["position"][arm]) + Counter(b["position"][arm]),
                s["position"][arm],
            )
            self.assertEqual([a["hits"][arm], b["hits"][arm]], s["hits"][arm])
            for k in ("immediate", "future"):
                self.assertAlmostEqual((a[k][arm] + b[k][arm]) / 2, s[k][arm])
