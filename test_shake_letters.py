import unittest
import shake_letters as study


class TestStudy(unittest.TestCase):
    def test_permute(self):
        notes = study.notes()
        self.assertEqual(len(set(study.LETTERS)), 8)
        for i in range(8):
            self.assertTrue(notes["personal"][i].startswith(notes["table"][i]))
            self.assertTrue(notes["other"][i].endswith(study.LETTERS[(i + 4) % 8]))

    def test_bins(self):
        from shake_plateau import saved
        from shake_lab import split

        for t in saved("plateau")["traces"]:
            group = study.bins(t)
            self.assertEqual(sum(n for n, _ in group), len(split(t["i"])[1]))
            self.assertEqual(len(group), 4)
