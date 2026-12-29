import unittest
import spread_days as m


class Study(unittest.TestCase):
    def test_dev(self):
        dev = m.rounds(1)[0]
        rows = [r for r in dev["cases"] if r["diff"]]
        self.assertEqual(len(rows), 6)
        self.assertEqual([r["n"] for r in rows], [14, 16, 16, 16, 18, 19])
        self.assertEqual([r["spread"]["wins"] for r in rows], [6, 3, 6, 6, 7, 6])
        self.assertEqual([r["cluster"]["info"] for r in rows], [20, 15, 15, 26, 16, 29])

    def test_rule(self):
        self.assertTrue(m.accept(0.03, 0.001))
        self.assertFalse(m.accept(0.029, 0.002))
        self.assertIsNone(m.accept(None, 0.01))
        self.assertFalse(m.accept(0.04, 0))

    def test_control(self):
        v = [[1] * 4] * 4 + [[0] * 4] * 4
        self.assertEqual(m.votes(v, True), [2] * 8)
        self.assertEqual(m.votes(v, False), [4] * 4 + [0] * 4)
        for n in range(8, 32):
            days = [list(range(4 * i, 4 * i + 4)) for i in range(n)]
            for j in range(4):
                self.assertEqual(
                    sorted(m.pick(days, i, True)[j] for i in range(n)),
                    [r[j] for r in days],
                )

    def test_budget(self):
        self.assertEqual(
            m.dates(["0000000"] * 4 + ["-"] + ["0000000"] * 3), [[(0,) * 7] * 4]
        )
        self.assertEqual(len(m.rounds(1)), 1)

    def test_hidden(self):
        x = [(0, 1, 0, 0, 0, 1, 0)] * 8
        y = [(0, 0, 1, 0, 0, 1, 0)] * 8
        r1 = m.case("s", 5, x, y, [x[:4]] * 8, x)
        r2 = m.case("s", 5, x, y, [x[:4]] * 8, y)
        self.assertEqual(r1["spread"], r2["spread"])
        self.assertNotEqual(r1["future"], r2["future"])
        self.assertEqual(r1["local"], 1)
        self.assertEqual(r1["peer"], 2)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "spread_days.json").read_text().strip())

    def test_unpaid(self):
        from unittest.mock import patch

        class Forbidden:
            def __getitem__(self, k):
                raise AssertionError("unpaid observation")

        rows = [(0, 1, 0, 0, 0, 1, 1)] * 4
        with patch.object(m, "schedule", side_effect=AssertionError("unpaid schedule")):
            x = m.case("site", 5, rows, rows, [[Forbidden()] * 4] * 9, rows)
        self.assertFalse(x["diff"])
        self.assertEqual(x["scores"]["spread"], 1)
        self.assertEqual(x["cluster"]["info"], 0)
