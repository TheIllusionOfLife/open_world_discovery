import unittest
import pointer_use as m


class Study(unittest.TestCase):
    def test_dev(self):
        for g in m.tasks():
            for pair in g["test"]:
                a, b = pair
                self.assertEqual(sum(x != y for x, y in zip(a["rows"], b["rows"])), 1)
                self.assertNotEqual(a["target"], b["target"])
                self.assertEqual(a["target"][:-1], b["target"][:-1])
                self.assertTrue(all(v + w == 1000 for n, v, w in a["rows"]))
            self.assertEqual(m.mem.majority(g)["pairs"], 0)

    def test_hidden(self):
        g = m.tasks()[0]
        case = g["test"][0][0]
        wrong = g["routes"][1]
        selected = m.compare(case, wrong, True)
        full = m.compare(case, wrong, False)
        self.assertIn(wrong, selected)
        self.assertNotIn(g["routes"][0], selected)
        for row in case["rows"]:
            self.assertIn(" ".join(map(str, row)), full)

    def test_budget(self):
        calls = []

        def first(a, p, ls):
            calls.append((a, p))
            return ls[0]

        r = m.run(first)["summary"]
        self.assertEqual(len(calls), 756)
        self.assertEqual([x[0] for x in calls[:108]], ["lookup"] * 108)
        self.assertFalse(r["passed"])
        self.assertEqual(r["peer"]["ceiling"], 12)

    def test_control(self):
        r = m.run(lambda *_: "")["summary"]
        self.assertEqual(r["missing"], 756)
        self.assertIsNone(r["passed"])
        self.assertEqual(r["peer"]["ceiling"], 0)

    def test_rule(self):
        self.assertTrue(m.accept(10, 7, 6, 6, 6))
        self.assertFalse(m.accept(10, 8, 6, 6, 6))
        self.assertFalse(m.accept(12, 8, 9, 3, 2))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "pointer_use.json").read_text().strip())
