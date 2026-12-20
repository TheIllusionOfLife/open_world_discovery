import unittest
import muse_witness as d


class TestStudy(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(len({d.log(o, True) for o in d.OPS}), 3)
        self.assertEqual(len({d.log(o, False) for o in d.OPS}), 1)

    def test_parser(self):
        self.assertEqual(d.decode("**C**", True), "and")
        self.assertIsNone(d.decode("letter B", False))
        self.assertIsNone(d.decode("D", True))

    def test_mechanic(self):
        for a in d.OPS:
            self.assertEqual(d.machine(d.log(a, True)), a)
            self.assertIsNone(d.machine(d.log(a, False)))
