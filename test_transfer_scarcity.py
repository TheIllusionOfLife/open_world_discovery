import unittest
import transfer_scarcity as t


class Study(unittest.TestCase):
    def test_warning(self):
        self.assertIn("only one", t.prompt("x", 1, 1))
        self.assertNotIn("only one", t.prompt("x", 1, 0))
        self.assertIn("Fine resolution: 11", t.prompt("x", 1, 2))
