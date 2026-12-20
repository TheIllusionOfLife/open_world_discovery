import unittest
import shake_withdraw as study


class TestStudy(unittest.TestCase):
    def test_retained(self):
        from shake_plateau import saved, prompt
        from shake_letters import LETTERS

        t = saved("plateau")["traces"][2]
        new = study.restore(t, "personal")
        self.assertEqual(len(new["history"]), 7)
        self.assertLess(new["loss"], t["loss"])
        self.assertNotIn(LETTERS[2], prompt(new, 7, ""))
        self.assertEqual(len(t["history"]), 6)

    def test_measure(self):
        x = study.changes(6, 5, 4)
        self.assertEqual(x["after"], 1)
        self.assertEqual(x["total"], 2)
        self.assertEqual(x["pulse"], 1)
