import unittest
from datetime import timedelta
import assay_commute as c


class TestTiming(unittest.TestCase):
    def test_time_block_and_pair_exclusion(self):
        peer, practice, held = c.split()
        self.assertEqual(list(map(len, [peer, practice, held])), [58, 120, 180])
        self.assertLess(practice[-1].day, held[0].day)
        days = [
            p.day - timedelta(days=n) for p in peer + practice + held for n in [0, 7]
        ]
        self.assertEqual(len(days), len(set(days)))

    def test_strip_target_before_training(self):
        peer, practice, _ = c.split()

        def strip(rows):
            return [
                r._replace(bits={k: v for k, v in r.bits.items() if k != 17})
                for r in rows
            ]

        self.assertEqual(c.teach(peer), c.teach(strip(peer)))
        teacher = c.teach(peer)
        self.assertEqual(
            c.practice(practice[:12], teacher, 3),
            c.practice(strip(practice[:12]), teacher, 3),
        )

    def test_two_actions_per_day(self):
        actions = c.schedule([True, False] * 6, (0, 3), 41)
        for key, v in actions.items():
            self.assertEqual(len(v), 24)
        self.assertCountEqual(actions["guided"], actions["replay"])
        for i in range(12):
            self.assertEqual(actions["guided"][2 * i + i % 2], 3 if i % 2 == 0 else 0)
            self.assertEqual(
                actions["guided"][2 * i + 1 - i % 2], actions["solo"][2 * i + 1 - i % 2]
            )

    def test_exposure_control(self):
        controls = c.exposure_controls()
        self.assertEqual(controls["variance"], controls["work8"])
        self.assertEqual(controls["off8"]["hours"], [8, 16])
        self.assertEqual(controls["work8"]["hours"], [16, 8])
        for name in ("work8", "off8"):
            self.assertNotEqual(controls[name]["guided"], controls[name]["replay"])
