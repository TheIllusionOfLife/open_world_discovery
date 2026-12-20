import unittest
import cycle_address as study


class TestStudy(unittest.TestCase):
    def test_recipient(self):
        from cycle_replay import read

        archive = read("replay")
        for i in range(24):
            self.assertEqual(
                study.personal(archive, i // 2, i % 2), archive[i ^ 1]["note"]
            )

    def test_wrong_block(self):
        with self.assertRaises(ValueError):
            study.personal([dict(block=5, seen=0, note="x")], 0, 1)

    def test_counts(self):
        from cycle_replay import read

        self.assertEqual(study.detail(read("practice"))["fixed"], 19)
