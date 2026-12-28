import unittest
import row_filter as m


class Study(unittest.TestCase):
    def test_dev(self):
        from collections import Counter

        cnt = Counter()
        for i in range(16):
            x, y = m.table(i)
            self.assertEqual(sum(x), 100)
            self.assertEqual(sum(y), 100)
            self.assertNotEqual(x[0] > 50, y[0] > 50)
            self.assertEqual(abs(x[0] - 50) < 17, i // 2 % 2 == 0)
            cnt[(x[0] > 50, abs(x[0] - 50) < 17, i % 8 < 4)] += 1
        self.assertEqual(list(cnt.values()), [2] * 8)

    def test_hidden(self):
        r = m.prompt(0, 0, 0, "correct")
        s = m.prompt(0, 0, 0, "wrong")
        self.assertIn("A 51 49", r)
        self.assertIn("A 32 68", s)
        self.assertEqual(r.replace("51 49", "32 68"), s)

    def test_rule(self):
        self.assertTrue(m.accept(12, 5, 12, 24))
        self.assertFalse(m.accept(11, 5, 12, 24))
        self.assertFalse(m.accept(14, 8, 11, 30))

    def test_budget(self):
        n = []

        def yes(t, a, ls):
            n.append(t)
            return True

        r = m.run(yes)["summary"]
        self.assertEqual(len(n), 192)
        self.assertEqual(r["correct"]["hits"], 32)
        self.assertEqual(r["correct"]["full"], 0)
        self.assertEqual(r["correct"]["false_accept"], 32)

    def test_control(self):
        self.assertEqual(
            m.run(lambda *_: None), dict(summary=dict(passed=None, missing=192))
        )
        perfect = [True, False, False, True]
        self.assertEqual(m.score(0, perfect)["full"], 1)
        self.assertEqual(m.score(1, perfect)["hits"], 0)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "row_filter.json").read_text().strip())
