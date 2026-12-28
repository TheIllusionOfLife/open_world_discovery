import unittest
import season_pair as m


class Study(unittest.TestCase):
    def test_dev(self):
        b = m.c.fit(m.c.load()[0])
        self.assertEqual(
            m.train(b),
            {70: [70, 70, 50, 70], 200: [200, 200, 50, 70], 0: [70, 200, 50, 70]},
        )

    def test_rule(self):
        self.assertEqual(
            [m.season(i) for i in range(1, 13)], [0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 0]
        )
        self.assertEqual(
            m.actions(200, 0, {70: [70] * 4, 200: [200, 200, 50, 70], 0: [70] * 4}),
            dict(region=200, static=200, pooled=70, rotated=50, swapped=70),
        )

    def test_control(self):
        rows = {
            i: {q: m.F(int(i == 12 and q == 70)) for q in m.p.SECOND}
            for i in range(1, 13)
        }
        self.assertEqual(m.table([rows])[0], 70)
        rows.pop(5)
        with self.assertRaises(ValueError):
            m.table([rows])

    def test_hidden(self):
        b = m.c.fit(m.c.load()[0])
        r = m.c.load()[1]
        a = m.group(b, r)
        self.assertEqual(sum(v["n"] for v in a.values()), len(r))
        self.assertEqual(sum(v["hits"][70] for v in a.values()), 315)

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "season_pair.json").read_text().strip())

    def test_direction(self):
        from pathlib import Path

        report = m.json.loads(
            (
                Path(m.__file__).parent / "research/guard/season-pair/analysis.json"
            ).read_text()
        )
        rows = m.run()["by_site"].values()
        wins = sum(r["static"] > 0 for r in rows)
        losses = sum(r["static"] < 0 for r in rows)
        self.assertEqual((wins, losses), (6, 5))
        self.assertIn(
            f"Regional beats static at {wins}/{len(rows)} sites and loses at {losses}",
            report["observation"],
        )
