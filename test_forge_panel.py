import unittest
import forge_panel as d


class TestStudy(unittest.TestCase):
    def test_extremes(self):
        v = [1, -2, 3, 4, -5, 6]
        self.assertEqual(sorted(d.extreme(v, 4)), [-5, -2, 4, 6])

    def test_metrics(self):
        a = d.account(4, 5, 0.25)
        self.assertEqual(a, [4.25, 0.25, 0])
        self.assertEqual(d.account(5, 4, 0.25), [4.75, 0, 0.75])
