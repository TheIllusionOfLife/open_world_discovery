import unittest
import lens_field as study


class TestStudy(unittest.TestCase):
    def test_match(self):
        self.assertTrue(study.match((1, 1, 1, 1), (1.3, 1, 1, 1.02)))
        self.assertFalse(study.match((1, 1, 1, 1), (1.3, 1.3, 1, 1)))
        self.assertFalse(study.match((1, 1, 1, 1), (1, 1, 1, 1)))

    def test_distinct(self):
        for i in study.FIELD:
            ids = study.choose(i)
            self.assertIn(len(ids), (0, 4))
            self.assertEqual(len(set(ids)), len(ids))
