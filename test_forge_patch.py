import unittest
import forge_patch as d


class TestStudy(unittest.TestCase):
    def test_pair(self):
        r = dict(options={"D": [1, 2, 3], "C": [2, 1, 7], "S": [2, 1, 3]})
        self.assertEqual(d.pair(r), ("D", "C"))

    def test_default(self):
        self.assertTrue(d.take("A", True))
        self.assertFalse(d.take("?", True))
        self.assertTrue(d.take("B", False))

    def test_strict(self):
        rows = [
            dict(x=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1]], e=[4, 8, 7]),
            dict(x=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1]], e=[3, 1, 2]),
        ]
        self.assertEqual(d.opposing("C", "D", rows), (0, 1))
