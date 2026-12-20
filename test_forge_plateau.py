import unittest
import forge_plateau as d


class TestStudy(unittest.TestCase):
    def test_plateau(self):
        self.assertTrue(d.stalled([98, 96, 95, 95, 94.96]))
        self.assertFalse(d.stalled([98, 96, 95, 95, 94.9]))

    def test_reject(self):
        t = dict(x=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1]], e=[7, 3, 4])
        self.assertEqual(d.accept("C", "?", [t]), "C")
        self.assertEqual(d.accept("D", "C", [t]), "C")
        self.assertEqual(d.accept("D", "2*D", [t]), "D")
