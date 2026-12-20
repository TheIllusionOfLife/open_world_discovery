import unittest
import forge_experiment as d


class TestStudy(unittest.TestCase):
    def test_space(self):
        self.assertEqual(len(d.PLANS), 1820)
        self.assertEqual(d.identify([]), 0)
        self.assertEqual(d.identify(range(16)), 8)

    def test_response(self):
        self.assertEqual(d.measure([0, 3, 12], 0), [0, 0, 1])
        self.assertEqual(d.decode("0001 1010 invalid 1000"), [1, 10, 8])
