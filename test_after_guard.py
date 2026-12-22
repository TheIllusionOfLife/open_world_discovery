import unittest
import after_guard as study


class TestStudy(unittest.TestCase):
    def test_no_change_on_tie(self):
        rows = [((0, 1, 0), 1, 1), ((1, 0, 0), 0, 1)]
        self.assertEqual(study.revise(rows, 0, 0, 2, False), 2)

    def test_only_seen_branch(self):
        rows = [((0, 1, 0), 1, 1), ((0, 0, 0), 0, 1), ((1, 0, 1), 1, 8)]
        self.assertEqual(study.revise(rows, 0, 0, 2, False), 1)
        self.assertEqual(study.revise(rows, 0, 1, 2, False), 2)
