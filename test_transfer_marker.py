import unittest
import transfer_marker as t


class Study(unittest.TestCase):
    def test_marker(self):
        self.assertAlmostEqual(t.result(1)["shift"], t.optimal(6))
        self.assertAlmostEqual(t.result(0.5)["mix"], t.result(0.5)["shuffle"])
