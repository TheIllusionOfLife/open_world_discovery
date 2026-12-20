import unittest
import dissent_route as d


class TestStudy(unittest.TestCase):
    def test_design(self):
        a = d.paths("auto", 1, 0)
        self.assertEqual(len(set(a["base"] + a["pool"])), 21)
        for b in a["routes"].values():
            self.assertEqual(len(set(b)), 3)
            self.assertEqual(b[0], a["first"])

    def test_surprise(self):
        self.assertEqual(d.switch(2, 1), "near")
        self.assertEqual(d.switch(1, 1), "cover")
