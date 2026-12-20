import unittest
import cycle_execute as study


class TestStudy(unittest.TestCase):
    def test_balanced(self):
        rows = list(study.cases())
        self.assertEqual(len(rows), 160)
        self.assertEqual(len(set(x["key"] for x in rows)), 160)
        self.assertEqual(sum(r["correct"] == "A" for r in rows), 80)

    def test_json_order(self):
        import io
        from relay import Session

        with self.assertRaises(ValueError):
            Session(io.StringIO(""), None).query("26b", "bad", "q", "json", labels="AA")

    def test_wrong_letter(self):
        self.assertEqual(
            study.summarize([(r, "A") for r in study.cases()])["robust"], 0
        )

    def test_perfect(self):
        self.assertEqual(
            study.summarize([(r, r["correct"]) for r in study.cases()])["robust"], 20
        )
