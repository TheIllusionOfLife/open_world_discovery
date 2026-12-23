import unittest
import transfer_witness as t


class Study(unittest.TestCase):
    def test_witness(self):
        for i in range(3):
            self.assertEqual(t.panel(i, True)[i], "Y")
            self.assertEqual(t.panel(i, False).count("Y"), 2)
