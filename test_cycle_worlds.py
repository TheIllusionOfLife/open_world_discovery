import unittest
import cycle_worlds as study


class TestStudy(unittest.TestCase):
    def test_exact(self):
        for f in study.WORLDS:
            r = study.world(f)
            self.assertEqual(study.bounds(r)["adaptive"], 1)
            self.assertEqual(
                study.control(r, "split"),
                study.control([row for row in reversed(r)], "split"),
            )

    def test_tie(self):
        self.assertEqual(study.best({1: 5, 2: 5, 3: 4}), [1, 2])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            study.control(["0001"], "other")
