import unittest
import muse_bounds as d


class TestStudy(unittest.TestCase):
    def test_values(self):
        rows = [
            dict(valid={"a": False}, plans={"a": "X"}),
            dict(valid={"a": True}, plans={"a": "Y"}),
        ]
        self.assertEqual(d.possible(rows, {"X": 3, "Y": 1}, "a"), [2, 1])

    def test_diff(self):
        self.assertEqual(d.interval([1, 5], [2, 3]), [-2, 3])

    def test_full(self):
        p = d.bundle()
        for a in d.ARMS:
            self.assertEqual(len(d.possible(p, dict.fromkeys(d.POLICIES, 1), a)), 81)
