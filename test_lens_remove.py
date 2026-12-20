import unittest
import lens_remove as study


class TestStudy(unittest.TestCase):
    def test_one_site(self):
        self.assertEqual(
            set(study.variants("c * abs(s - w)")),
            {"c", "abs(s - w)", "c * (s - w)", "c * abs(s)", "c * abs(w)"},
        )
        self.assertEqual(study.variants("0"), [])

    def test_refit(self):
        out = study.check({"i": 0, "best": "c*s"})
        self.assertEqual(out["simple_loss"], 100)
        self.assertEqual(out["count"], 2)
