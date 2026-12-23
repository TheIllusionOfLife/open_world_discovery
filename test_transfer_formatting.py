import unittest
import transfer_formatting as t


class Study(unittest.TestCase):
    def test_prompt(self):
        self.assertIn("Lab201", t.task(0, 1, 0))
        self.assertNotEqual(t.task(0, 1, 0), t.task(0, 1, 1))
