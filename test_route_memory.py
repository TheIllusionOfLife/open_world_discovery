import unittest
import route_memory as m


class Study(unittest.TestCase):
    def test_dev(self):
        groups = m.histories()
        self.assertEqual(len(groups), 12)
        for g in groups:
            pool = set()
            for k, (train, pair) in enumerate(zip(g["train"], g["test"])):
                a, b = pair
                self.assertEqual(len({r for r in g["routes"]}), 3)
                self.assertNotEqual(a["target"], b["target"])
                self.assertEqual(a["target"][:-1], b["target"][:-1])
                self.assertEqual(sum(x != y for x, y in zip(a["rows"], b["rows"])), 1)
                for x in [a, train]:
                    pool.update(max(left, r) for n, left, r in x["rows"])
                self.assertEqual(
                    [
                        n
                        for n, left, r in train["rows"]
                        if ("L" if left > r else "R") == train["target"][-1]
                    ],
                    [g["routes"][k]],
                )
            self.assertEqual(len(pool), 18)
            self.assertEqual(m.majority(g)["pairs"], 0)
            self.assertEqual(m.majority(g)["hits"], 3)

    def test_hidden(self):
        g = m.histories()[0]
        self.assertNotIn("Supporting", m.practice(g, "solo"))
        self.assertIn("Supporting", m.practice(g, "peer"))
        self.assertNotEqual(m.practice(g, "peer"), m.practice(g, "wrong"))
        p = m.query(g["test"][0][0], "memory")
        self.assertIn("memory", p)
        self.assertNotIn("Supporting", p)
        self.assertNotIn("winner=", p)
        self.assertEqual(
            m.parse("amber -> lake TEAL->park ruby->hill", g), ["lake", "park", "hill"]
        )
        self.assertIsNone(m.parse("amber->lake amber->hill", g)[0])

    def test_rule(self):
        self.assertTrue(m.accept(24, 18, 15, [1, 5]))
        self.assertFalse(m.accept(24, 18, 15, [0, 6]))
        self.assertEqual(m.clean(" a" * 150), ("a" + (" a" * 149))[:240])
        self.assertEqual(m.clean("Example 42"), "")

    def test_budget(self):
        seq = []

        def fake(a, p, ls):
            seq.append(ls)
            return "memory" if ls is None else ls[0]

        s = m.run(fake)["summary"]
        self.assertEqual(len(seq), 252)
        self.assertTrue(all(x is None for x in seq[:36]))
        self.assertFalse(s["passed"])
        self.assertEqual(s["peer"]["pairs"], 0)
        self.assertEqual(s["solo"]["address"], 24)

    def test_control(self):
        r = m.run(lambda *_: "")["summary"]
        self.assertEqual((r["invalid_notes"], r["invalid_calls"]), (36, 216))
        self.assertIsNone(r["passed"])
        g = m.histories()[0]
        good = [x["target"] for t in g["test"] for x in t]
        self.assertEqual(m.score(g, good)["pairs"], 3)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "route_memory.json").read_text().strip())


class AmbiguousNotes(unittest.TestCase):
    def test_list_after_single_arrow_is_not_one_address(self):
        g = m.histories()[0]
        self.assertEqual(
            m.parse("amber->lake, park, hill\nteal->hill\nruby->park", g),
            [None, "hill", "park"],
        )
        self.assertEqual(
            m.parse("amber->lake or park; teal->hill, ruby ->lake", g),
            [None, "hill", "lake"],
        )
        self.assertIsNone(m.parse("amber->lake amber->park, hill", g)[0])
