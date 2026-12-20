import unittest
import cycle_audit as study


class TestStudy(unittest.TestCase):
    def test_expected(self):
        self.assertEqual(study.score("LR", "LR"), (1, 0.75))
        self.assertEqual(study.score("LL", "LR"), (0.75, 0.75))

    def test_bad_model(self):
        with self.assertRaises(ValueError):
            study.check("model", "a", "b")

    def test_integrity(self):
        totals = study.run()
        self.assertLessEqual(totals["calls"], 1200)
        self.assertEqual(totals["calibration"], 18)
        self.assertEqual(totals["paths"]["address"]["correct"], 29)

    def test_fixed_middle_is_ambiguous(self):
        menus = [("fixed", "branch", "first"), ("first", "branch", "fixed")]
        self.assertEqual(study.invariant(menus), {"branch"})
        self.assertEqual(study.invariant(menus + [("branch", "first", "fixed")]), set())

    def test_order_sensitivity(self):
        out = study.position_check(study.ledger()[1]["portability"])
        self.assertEqual(out["unresolved"], {"practice": 6, "replay": 3})
        self.assertEqual(out["separated"], {"practice": 0, "replay": 0})
