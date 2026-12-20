import unittest
import lens_start as study


class TestStudy(unittest.TestCase):
    def test_reject(self):
        x = study.add(study.start(0), "bad")
        self.assertEqual((x["best"], x["curve"]), ("0", [100]))

    def test_stop(self):
        self.assertTrue(study.stalled([100, 90, 90, 89.51]))
        self.assertFalse(study.stalled([100, 90, 89.5, 89.5]))

    def test_blind(self):
        t = study.add(study.start(0), "s*w")
        self.assertIn("s*w", study.prompt(t))
        self.assertNotIn("s*w", study.prompt(t, masked=True))
        self.assertEqual(set(study.profile(t)), set("csfw"))
