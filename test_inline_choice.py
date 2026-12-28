import unittest
import inline_choice as m


class Study(unittest.TestCase):
    def test_dev(self):
        from collections import Counter

        c = Counter()
        for i, p in enumerate(m.items()):
            a, b = p["rows"]
            self.assertEqual([u[0] for u in a], [u[0] for u in b])
            self.assertEqual(sum(u[1] for u in a), sum(u[1] for u in b))
            self.assertEqual(sum(u != v for u, v in zip(a, b)), 2)
            for t, g in enumerate((a, b)):
                z = [
                    max(round(12 * m.h.score(g, k)) for k in m.h.PLANS if k[0] == j)
                    for j in range(3)
                ]
                self.assertEqual(z, p["scores"][t])
                self.assertEqual(max(z) - min(z), 1)
                self.assertEqual(z.count(max(z)), 1)
            k = tuple(s.index(max(s)) for s in p["scores"])
            self.assertNotEqual(*k)
            c[k] += 1
        self.assertEqual(sorted(c.values()), [2] * 6)

    def test_hidden(self):
        p = m.items()[0]
        for view in range(2):
            plain = m.prompt(p, view, 0, "solo")
            rich = m.prompt(p, view, 0, "rule")
            self.assertEqual(
                plain.replace(
                    "L M N target",
                    " ".join(n + "[" + v + "]" for n, v in zip("LMN", m.codes(view)))
                    + " target",
                ),
                rich,
            )

    def test_budget(self):
        logs = []

        def ask(t, a):
            logs.append(a)
            return "00"

        r = m.run(ask)
        self.assertEqual(len(logs), 96)
        self.assertEqual(logs[:4], ["solo", "rule", "rule", "solo"])
        self.assertEqual(r["summary"]["rule"]["paired"], 0)
        self.assertEqual(r["summary"]["solo"]["hits"], 16)

    def test_control(self):
        self.assertEqual(m.run(lambda *_: "")["summary"], dict(passed=None, missing=96))

    def test_rule(self):
        self.assertTrue(m.accept(8, 4, 4, 3))
        self.assertFalse(m.accept(8, 3, 8, 4))
        self.assertFalse(m.accept(12, 7, 6, 2))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "inline_choice.json").read_text().strip()
        )
