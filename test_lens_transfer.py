import unittest
import lens_transfer as study


class TestStudy(unittest.TestCase):
    def test_route(self):
        from lens_start import read

        for i in range(12, 24):
            self.assertEqual(
                study.lesson("tested", i), read("lesson")["notes"]["tested"][i - 12]
            )
            self.assertEqual(study.lesson("blank", i), "")

    def test_untouched(self):
        from lens_start import prompt, start

        self.assertNotIn("two by two", prompt(start(12), study.lesson("tested", 12)))
