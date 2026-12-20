import unittest
import lens_reset as study


class TestStudy(unittest.TestCase):
    def test_paired(self):
        from lens_start import read

        ts = read("start")["states"]
        self.assertEqual(study.gain(ts)["mean"], 0)
        with self.assertRaises(ValueError):
            study.gain(ts[::-1])

    def test_history(self):
        self.assertEqual(len(study.base()), 12)
