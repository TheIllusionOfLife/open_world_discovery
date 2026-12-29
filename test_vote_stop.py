import unittest
import vote_stop as m


class Study(unittest.TestCase):
    def test_dev(self):
        b = m.c.fit(m.c.load()[0])
        summary = [
            m.audit(b, [h for d, h in rows if d.startswith("2025")])
            for rows in m.d.data()
        ]
        self.assertEqual(sum(r["cost"]["directed"] for r in summary), 64)
        self.assertAlmostEqual(
            sum(r["cost"]["random"] for r in summary), 79.17315179259006
        )
        self.assertEqual(sum(r["cost"]["width"] for r in summary), 73)

    def test_control(self):
        from itertools import permutations

        cases = [(-1, 1, -1), (-1, 0, -1), (0, 1, 1), (0, 1, 1)]
        outcomes = [1, -1, 1, 0]
        trials = [
            m.verify(cases, list(order), outcomes.__getitem__)[1]
            for order in permutations(range(4))
        ]
        self.assertEqual(m.expected(cases, outcomes), m.F(sum(trials), len(trials)))

    def test_hidden(self):
        items = [(-1, 0, -1), (0, 1, 1)]
        self.assertEqual(m.verify(items, [1, 0], lambda j: {1: 0}[j])[:2], (False, 1))
        self.assertEqual(
            m.verify([(-1, 0, 0)], [0], lambda j: self.fail())[:2], (False, 0)
        )
        with self.assertRaises(ValueError):
            m.verify([(0, 1, 1)], [0], lambda j: -1)

    def test_rule(self):
        b = m.c.fit(m.c.load()[0])
        for _, h in m.c.load()[1]:
            lo, hi, v = m.bounds(b, {p: h[p] for p in (100, 70, 50)})
            self.assertLessEqual(lo, m.vote(m.d.screen(b, h), m.c.target(h)))
            self.assertGreaterEqual(hi, m.vote(m.d.screen(b, h), m.c.target(h)))

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "vote_stop.json").read_text().strip())
