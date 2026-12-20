import unittest
import pulse_withdraw as study


class TestStudy(unittest.TestCase):
    def test_initial_groups(self):
        groups = study.initial()
        self.assertEqual(len(groups), 7)
        for ts in groups.values():
            self.assertEqual([len(t["log"]) for t in ts], [1] * 8)

    def test_increment_excludes_first(self):
        self.assertEqual(
            study.extra([{"curve": [98, 95, 90]}, {"curve": [90, 90, 90]}]), 4
        )
