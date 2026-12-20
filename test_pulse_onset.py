import unittest
import pulse_onset as study


class TestStudy(unittest.TestCase):
    def test_threshold(self):
        self.assertTrue(study.stalled([100, 99, 99, 98.6]))
        self.assertFalse(study.stalled([100, 99, 99, 98.5]))

    def test_invalid(self):
        a = study.start(0)
        b = study.update(a, "y+1")
        self.assertEqual(b["loss"], 100)
        self.assertIsNone(b["log"][0][1])
        self.assertEqual(a["log"], [])

    def test_blind(self):
        text = study.prompt(study.start(0), "")
        self.assertNotIn("airfoil", text.lower())
        self.assertNotIn("yacht", text.lower())

    def test_duplicate(self):
        st = study.update(study.start(0), "c*c")
        self.assertEqual(study.update(st, "c * c")["loss"], st["loss"])
