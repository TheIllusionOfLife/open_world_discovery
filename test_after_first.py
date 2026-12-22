import unittest
import after_first as study


class TestStudy(unittest.TestCase):
    def test_blind(self):
        s = study.text(0, 0, "A")
        self.assertIn("weight", s)
        self.assertNotIn("PQRS", s)
        self.assertNotIn("Accuracy", s)

    def test_partial(self):
        self.assertEqual(study.action("C"), 2)
        self.assertIsNone(study.action("B", 1))
        self.assertIsNone(study.action("AB"))
        self.assertEqual(study.describe(0, 0, None)["ceiling"], 0.5)
