import unittest
import transfer_replicas as t


class Study(unittest.TestCase):
    def test_balance(self):
        self.assertEqual(t.records(1, 0, 0).count("9/5"), 2)
        self.assertEqual(t.records(1, 0, 1).count("9/5"), 0)
        self.assertEqual(t.records(1, 0, 2).count("9/5"), 3)

    def test_target(self):
        self.assertIn("new site", t.target("test at the same site"))
