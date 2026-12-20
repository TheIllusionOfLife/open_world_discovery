import unittest
import split_revise as d


class TestStudy(unittest.TestCase):
    def test_audit(self):
        rs = [
            {"x": [[1, 0, 0, 0], [0, 1, 0, 0]], "loss": [4, 2]},
            {"x": [[1, 0, 0, 0], [0, 1, 0, 0]], "loss": [2, 3]},
        ]
        self.assertEqual(d.delta("C", rs), (1, 0.5))

    def test_invert(self):
        t = d.notes(1, 2)
        self.assertEqual(t["true"], d.notes(2, 1)["false"])
        self.assertNotIn("1.", t["harm"])

    def test_fallback(self):
        self.assertEqual(d.keep("D", "C/S"), "D")
        self.assertEqual(d.keep("D", "C"), "C")
