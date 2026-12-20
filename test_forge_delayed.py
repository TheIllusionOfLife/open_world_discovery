import unittest
import forge_delayed as d


class TestStudy(unittest.TestCase):
    def test_frozen(self):
        x = d.plans()
        self.assertEqual(len(x), 8)
        self.assertTrue(all(v["cover"] == "C" for v in x))

    def test_pick(self):
        self.assertEqual(
            d.select("C", 3, 4, {"S": [2, 7, 5], "D": [2.5, 9, 3]}, True), "D"
        )
        self.assertEqual(d.select("C", 2, 4, {"S": [2, 7, 3]}, False), "C")
