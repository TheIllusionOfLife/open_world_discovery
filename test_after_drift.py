import unittest
import after_drift as study


class TestStudy(unittest.TestCase):
    def test_flip_only_selector(self):
        rows = [((0, 0, 1), 1, 2), ((0, 0, 1), 0, 3)]
        self.assertEqual(study.drift(rows, 1, 1), [((0, 1, 1), 1, 2), rows[1]])
        self.assertEqual(rows[0][0], (0, 0, 1))

    def test_clean(self):
        r = study.run(0)
        self.assertEqual(r["all"], r["recent"])
