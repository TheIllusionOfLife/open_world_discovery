import unittest
import after_active as study


class TestStudy(unittest.TestCase):
    def test_no_labels(self):
        s = [((0, 0, 1), 0, 1), ((1, 0, 1), 1, 1)]
        pool = [(0, 0, 0), (0, 0, 0), (1, 0, 1)]
        self.assertEqual(study.pick(s, 0, pool, 2), [2, 0])

    def test_tie(self):
        self.assertIsNone(study.predict([], (1, 0, 1)))
        self.assertEqual(study.flip((0, 0, 1), 1), (0, 1, 1))
