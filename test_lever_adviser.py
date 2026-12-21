import unittest
import lever_adviser as d


class TestStudy(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(d.pick("CAB", list(range(5))), (0, 1, 2))
        self.assertIsNone(d.pick("AAC", [0, 1, 2]))
        self.assertIsNone(d.pick("ABF", list(range(5))))

    def test_rotation(self):
        for k in d.NAMES:
            for j in range(len(d.NAMES[k])):
                p, order = d.prompt(k, j, 0)
                self.assertEqual(sorted(order), list(range(len(order))))
                self.assertEqual(d.pick("ABC", order), tuple(sorted(order[:3])))

    def test_fallback(self):
        self.assertEqual(d.score("cpu", None), d.evaluate("cpu", 3)["random"])
