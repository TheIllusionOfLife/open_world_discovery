import unittest
import pulse_closed as study


class TestStudy(unittest.TestCase):
    def test_checkpoint(self):
        from pulse_onset import read

        t = read("onset")["states"][0]
        self.assertEqual(study.prefix(t, 4), t)
        self.assertEqual(study.prefix(t, 2)["loss"], t["curve"][1])
        with self.assertRaises(ValueError):
            study.prefix(t, 5)

    def test_count(self):
        from pulse_onset import start, update

        t = update(update(start(0), "c*c"), "c * c")
        self.assertEqual(study.diversity(t), 1)

    def test_no_extension(self):
        from pulse_onset import read

        self.assertEqual(study.summary(read("onset")["states"])["gain"], 0)
