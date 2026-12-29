import unittest
import summer_screen as s


class Screen(unittest.TestCase):
    def test_cost_includes_unselected_and_incomplete(self):
        rows = [
            (1, "20250601", 12, 11, 2047),
            (1, "20250602", 11, 11, 2047),
            (1, "20250603", 10, 10, 1023),
            (2, "20250601", 9, 9, 511),
            (2, "20250701", 11, 11, 2047),
            (1, "20250101", 12, 11, 2047),
            (1, "20260601", 12, 11, 2047),
        ]
        result = s.tally(rows, {1}, {(1, "20250601")})
        self.assertEqual(result["all"]["slots"], 77)
        self.assertEqual(result["all"]["available"], 74)
        self.assertEqual(result["summer"]["profiles"], 6)
        self.assertEqual(result["groups"]["verified"]["available"], 11)
        self.assertEqual(result["groups"]["unselected"]["profiles"], 1)
        self.assertEqual(result["groups"]["excluded"]["profiles"], 2)
        self.assertEqual(result["groups"]["incomplete"]["profiles"], 1)
        self.assertEqual(result["groups"]["deployment"]["profiles"], 1)
        self.assertEqual(result["groups"]["outside"]["profiles"], 1)
        self.assertEqual(result["summer"]["incomplete"], 2)

    def test_site_selection(self):
        with self.assertRaises(ValueError):
            s.tally([(1, "20250601", 10, 10, 1023)], {1}, {(1, "20250601")})

    def test_source_days(self):
        import summer_refusal as r

        out = r.run()["screen"]
        self.assertEqual(out["groups"]["verified"]["profiles"], 216)
        self.assertEqual(out["groups"]["deployment"]["profiles"], 500)
        self.assertEqual(
            sum(v["profiles"] for v in out["groups"].values()), out["all"]["profiles"]
        )
