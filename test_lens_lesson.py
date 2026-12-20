import unittest
import lens_lesson as study


class TestStudy(unittest.TestCase):
    def test_no_symbols(self):
        for s in ["c", "s+w", "use 2 columns", "many " * 25, ""]:
            self.assertFalse(study.valid(s))
        self.assertTrue(study.valid("Look for strong pairwise interactions."))

    def test_single_difference(self):
        a = study.prompt("plain", 0)
        b = study.prompt("tested", 0)
        self.assertEqual(a, b.replace(study.diagnostic(0), ""))
        self.assertNotIn("two by two", b)
