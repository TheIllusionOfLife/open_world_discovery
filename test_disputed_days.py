import unittest
import disputed_days as m


class Study(unittest.TestCase):
    def test_control(self):
        from itertools import combinations

        for w, loss, t, k in [(3, 1, 2, 3), (2, 2, 0, 4), (0, 0, 8, 3), (2, 3, 3, 1)]:
            scores = [1] * w + [-1] * loss + [0] * t
            x = list(combinations(scores, k))
            self.assertEqual(
                m.prob(w, loss, t, k), m.F(sum(sum(v) > 0 for v in x), len(x))
            )

    def test_hidden(self):
        book = m.c.fit(m.c.load()[0])
        for d, h in m.c.load()[1][:100]:
            self.assertEqual(
                m.screen(book, h), m.screen(book, {q: h[q] for q in (100, 70, 50)})
            )

    def test_rule(self):
        self.assertEqual(m.training(2, 1, 3, 20)["selected"], 1)
        self.assertEqual(m.training(0, 0, 0, 40)["selected"], 0)
        self.assertEqual(m.training(2, 2, 11, 80)["information"], 4)
        self.assertEqual(m.training(4, 4, 16, 80)["information"], 6)

    def test_dev(self):
        import summer_refusal

        s = [
            m.evaluate(m.c.fit(m.c.load()[0]), rows) for rows in summer_refusal.deploy()
        ]
        self.assertAlmostEqual(
            float(
                m.mean(r["accuracy"]["selected"] - r["accuracy"]["uniform"] for r in s)
            ),
            0.01325,
            places=4,
        )

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "disputed_days.json").read_text().strip()
        )

    def test_budget_hour(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from zipfile import ZipFile
        import summer_screen

        with TemporaryDirectory() as d:
            name = "USM00072201-data.txt"
            with ZipFile(Path(d) / (name + ".zip"), "w") as z:
                z.writestr(
                    name,
                    "".join(
                        f"#USM00072201 2025 06 {day} {hour} 0000    0\n"
                        for day, hour in [("01", "00"), ("02", "12")]
                    ),
                )
            self.assertEqual(
                [r[1] for r in summer_screen.archive(Path(d), 72201, hour=0)],
                ["20250601"],
            )
            self.assertEqual(
                [r[1] for r in summer_screen.archive(Path(d), 72201)], ["20250602"]
            )

    def test_primary_and_adoption_are_separate(self):
        from pathlib import Path

        a = m.json.loads(
            (
                Path(m.__file__).parent / "research/guard/disputed-days/analysis.json"
            ).read_text()
        )
        s = m.run()["summary"]
        self.assertEqual(a["outcome_scope"], "fixed-label selection versus uniform")
        self.assertEqual(a["outcome"], "positive" if s["passed"] else "negative")
        self.assertEqual(a["adoption"], "pay" if s["pay"] else "do not pay")
        self.assertEqual((s["passed"], s["pay"]), (True, False))

    def test_offline_accounting(self):
        from pathlib import Path

        folder = Path(m.__file__).parent / "research/guard/disputed-days"
        a = m.json.loads((folder / "analysis.json").read_text())
        s = m.run()["summary"]
        n = s["n"] * (len(m.c.Q) - 2)
        self.assertEqual(a["offline_above_deployment"], n)
        self.assertIn(str(n), a["cost"])
        self.assertIn(f"{n:,}", (folder / "report_ja.md").read_text())
