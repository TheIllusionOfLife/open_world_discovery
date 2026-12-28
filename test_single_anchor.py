import unittest
import single_anchor as m


class Study(unittest.TestCase):
    def test_dev(self):
        from itertools import permutations

        data = m.groups()
        self.assertEqual(len(data), 18)
        for b in range(3):
            part = data[b * 6 : b * 6 + 6]
            self.assertEqual(
                {g["routes"] for g in part}, set(permutations(part[0]["names"]))
            )
            for g in part:
                self.assertEqual(g["mark"], b)
                for j, t in enumerate(g["test"]):
                    self.assertNotEqual(t[0]["target"][-1], t[1]["target"][-1])
                    self.assertEqual(
                        sum(x != y for x, y in zip(t[0]["rows"], t[1]["rows"])), 1
                    )
                    self.assertTrue(all(x + y == 1000 for n, x, y in t[0]["rows"]))

    def test_hidden(self):
        g = m.groups()[6]
        plain = m.practice(g, "solo")
        for a, v in zip(m.ARMS, [0, 1, 1, 3]):
            text = m.practice(g, a)
            self.assertEqual(text.count("Supporting record"), v)
            self.assertEqual(
                "\n".join(
                    line
                    for line in text.splitlines()
                    if "Supporting record" not in line
                ),
                plain,
            )
        self.assertNotEqual(m.practice(g, "one"), m.practice(g, "false"))

    def test_control(self):
        r = m.run(lambda *_: "")["summary"]
        self.assertIsNone(r["passed"])
        self.assertEqual([r["bad_notes"], r["bad_actions"]], [72, 648])
        self.assertEqual(r["one"]["pairs"], 0)

    def test_budget(self):
        seq = []

        def ask(a, p, ls):
            seq.append(ls)
            return "memory" if ls is None else ls[0]

        s = m.run(ask)["summary"]
        self.assertEqual([len(q or []) for q in seq], [0] * 72 + [3] * 216 + [2] * 432)
        self.assertEqual(s["one"]["address"], 12)
        self.assertFalse(s["passed"])

    def test_control_exclusion(self):
        from itertools import product

        hits = 0
        for g in product((0, 2), repeat=18):
            n = sum(g)
            if n >= 26:
                hits += m.accept(
                    n, n, 12, 9, [sum(g[i : i + 6]) - 4 for i in (0, 6, 12)]
                )
        self.assertEqual(hits, 12616)

    def test_rule(self):
        self.assertTrue(m.accept(26, 19, 15, 15, [1, 3, 0]))
        self.assertFalse(m.accept(25, 19, 15, 15, [1, 3, 0]))
        self.assertFalse(m.accept(26, 18, 10, 11, [1, 3, 3]))
        self.assertFalse(m.accept(26, 21, 17, 17, [0, 4, 0]))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "single_anchor.json").read_text().strip()
        )
