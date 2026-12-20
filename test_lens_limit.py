import unittest
import lens_limit as study


class TestStudy(unittest.TestCase):
    def test_exact(self):
        for i, t in enumerate(study.base()):
            row = study.old("readers", f"{i}/9")
            self.assertEqual(study.visible(t), row["body"]["messages"][0]["content"])

    def test_no_gain(self):
        self.assertEqual(study.stats(study.base())["gain"], 0)
