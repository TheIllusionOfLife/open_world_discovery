import unittest
import site_pair as m


class Study(unittest.TestCase):
    def test_dev(self):
        book = m.c.fit(m.c.load()[0])
        rates, pooled = m.donors(book)
        self.assertEqual(pooled, 70)
        self.assertEqual(m.choose([0, 0, 0, 1, 1, 3, 8, 35], rates), 200)
        self.assertEqual(m.choose([22, 5, 7, 6, 3, 2, 2, 1], rates), 70)
        self.assertTrue(all(0 <= v <= 1 for row in rates for v in row.values()))

    def test_hidden(self):
        book = m.c.fit(m.c.load()[0])
        rows = [(f"2024{i:04}", {100: -640}) for i in range(64)]
        self.assertEqual(m.pilot_bins(book, rows), [0, 0, 0, 48, 0, 0, 0, 0])
        with self.assertRaises(ValueError):
            m.pilot_bins(book, rows[:47])

    def test_rule_ties(self):
        self.assertEqual(m.choose([6] * 8, [dict.fromkeys(m.SECOND, 0)] * 8), 300)
        r = m.assignment([[1, 1, 0], [1, 1, 0], [0, 0, 1]])
        self.assertEqual(r["as_good"], 2)
        self.assertAlmostEqual(r["wrong"], 1 / 3)
        self.assertEqual(m.assignment([[2, 2], [2, 2]])["fraction"], 1)

    def test_control(self):
        b = m.c.fit(m.c.load()[0])
        rows = m.c.load()[1]
        s = m.score(b, rows)
        self.assertEqual(s["best"], 342)
        self.assertEqual(s["hits"][70], 315)
        self.assertEqual(sum(s["paired"][200]), 695)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "site_pair.json").read_text().strip())
