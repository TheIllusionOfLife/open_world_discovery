import unittest
import shake_voices as study


class TestStudy(unittest.TestCase):
    def test_voices(self):
        self.assertEqual(len(study.VOICES), 4)
        for note in study.VOICES.values():
            self.assertGreaterEqual(len(note.split()), 20)
            self.assertNotIn("log(", note)

    def test_ranking(self):
        stats = {
            "a": {"gain": 1, "stalled_gain": 0},
            "b": {"gain": 0.1, "stalled_gain": 0.1},
        }
        self.assertEqual(study.pick(stats), "b")
