import unittest
import pulse_once as study


class TestStudy(unittest.TestCase):
    def test_once(self):
        from pulse_novelty import CARDS

        self.assertEqual([study.note({"i": i}, 5) for i in range(8)], list(CARDS) * 2)
        self.assertEqual(study.note({"i": 1}, 6), "")

    def test_partition(self):
        self.assertEqual(study.gains([92, 90, 89, 88, 84, 83, 82, 80]), (4, 4))
