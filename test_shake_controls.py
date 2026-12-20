import unittest
import shake_controls as study


class TestStudy(unittest.TestCase):
    def test_duplicate(self):
        from shake_plateau import saved

        x = saved("plateau")["traces"][0]
        r = study.record(x, x["best"].replace(" ", ""))
        self.assertFalse(r["new"])
        self.assertEqual(r["gain"], 0)

    def test_invalid(self):
        from shake_plateau import saved

        x = saved("plateau")["traces"][0]
        r = study.record(x, "")
        self.assertFalse(r["escape"])
        self.assertEqual(r["gain"], 0)

    def test_fresh(self):
        from shake_plateau import saved

        x = saved("plateau")["traces"][0]
        self.assertNotIn(x["best"], study.message(x, "fresh", ""))
