import unittest
import transfer_consensus as t


class Study(unittest.TestCase):
    def test_inversion(self):
        self.assertNotEqual(t.lesson(0, 0, 0), t.lesson(0, 1, 0))
        self.assertEqual(t.lesson(0, 0, 1), t.lesson(0, 1, 1))
