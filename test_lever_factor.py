import unittest
import lever_factor as d


class TestStudy(unittest.TestCase):
    def test_spaces(self):
        self.assertEqual(d.clean("0101 1010"), "01011010")
        self.assertIsNone(d.clean("01011010."))

    def test_role(self):
        self.assertIn("Inspection chief: in past", d.SWAP["E"])
        self.assertNotIn("Mechanic:", d.SWAP["E"])

    def test_project(self):
        self.assertEqual(d.project("E5+", "11111111"), "01011111")
        self.assertIsNone(d.project("E5+", None))
