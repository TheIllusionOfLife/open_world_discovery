import unittest
import shake_plateau as study


class TestStudy(unittest.TestCase):
    def test_inert(self):
        root = study.initial(0)
        for p in ["y", "c", "0", "c/0"]:
            nxt = study.update(root, p)
            self.assertEqual(nxt["best"], "0")
            self.assertEqual(len(nxt["history"]), 1)
            self.assertEqual(root["history"], [])

    def test_threshold(self):
        self.assertTrue(study.stalled([7, 6, 5, 4.99, 4.99, 4.96]))
        self.assertFalse(study.stalled([7, 6, 5, 4.8, 4.7, 4.6]))

    def test_isolation(self):
        self.assertNotIn("holdout", study.prompt(study.initial(1), 0, ""))

    def test_equality(self):
        self.assertFalse(study.stalled([7, 6, 5, 5, 5, 4.95]))
