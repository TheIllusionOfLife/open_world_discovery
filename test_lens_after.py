import unittest
import lens_after as study


class TestStudy(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(set(study.initial()), {"none", "mechanic", "inspector"})
        self.assertTrue(
            all(len(t["log"]) == 5 for g in study.initial().values() for t in g)
        )

    def test_no_report(self):
        from lens_start import prompt

        for t in study.initial()["inspector"]:
            self.assertNotIn("quality", prompt(t))
            self.assertIn(t["log"][-1][0], prompt(t))
