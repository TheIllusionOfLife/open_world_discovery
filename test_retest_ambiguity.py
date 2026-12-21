import unittest
import retest_ambiguity as d


class TestStudy(unittest.TestCase):
    def test_both(self):
        self.assertEqual(len(d.group("both")), 10)
        self.assertNotIn("0011", d.group("both"))
        self.assertIn("0010", d.group("both"))

    def test_all(self):
        z = d.audit(d.group("all"))
        self.assertEqual(z["unique"], 0)
        self.assertEqual(z["optimal"], 0.5)

    def test_swap(self):
        self.assertEqual(d.audit(d.group("sym"), [1, 2])["swap"], 1)
        self.assertEqual(d.audit(d.group("sym"), [0, 3])["optimal"], 0.5)
