import unittest
import probe_invent as study


class TestStudy(unittest.TestCase):
    def test_parity(self):
        self.assertEqual(len(set(study.POOL + study.HELD)), 32)
        self.assertTrue(all(sum(x) % 2 for x in study.HELD))

    def test_parse(self):
        self.assertEqual(study.plan("0101 1010 0101"), [5, 10, 5])
        self.assertEqual(study.plan("0101 wrong 1010 1111"), [5, None, 10])

    def test_identify(self):
        self.assertEqual(study.unique([(0, 0, 1), (1, 0, 0)], 3), 1)
        self.assertEqual(study.unique([], 3), 0)
