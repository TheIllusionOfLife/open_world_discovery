import unittest
import transfer_revision as t


class Study(unittest.TestCase):
    def test_history(self):
        self.assertEqual(len(t.history()), 8)
        self.assertIn("12", t.edit("x", 0))
        self.assertNotIn("12", t.edit("x", 1))
