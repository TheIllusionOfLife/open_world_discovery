import unittest
import cycle_selection as study


class TestStudy(unittest.TestCase):
    def test_matches_original(self):
        from frontier_laws import lab, FAMILIES

        for f in FAMILIES:
            self.assertEqual(study.table(f, "dev/10", 0.12), lab(f, "dev/10"))

    def test_unfiltered(self):
        self.assertEqual(len(set(study.table("cell", "a", 0))), 6)

    def test_invalid_family(self):
        with self.assertRaises(ValueError):
            study.table("invalid", "a", 0)
