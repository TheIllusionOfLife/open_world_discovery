from pathlib import Path
import unittest

import dispute_sensor as d
import room_order as r


class Resolving(unittest.TestCase):
    def test_information_cutoff_and_all_16_blocks(self):
        splits = d.windows()
        self.assertEqual(len(splits), 16)
        self.assertEqual(
            [k for train, test in splits for k in train + test], list(r.load())[8:]
        )
        self.assertTrue(
            all(
                len(train) == len(test) == 4 and train[-1] < test[0]
                for train, test in splits
            )
        )
        self.assertEqual(len(set(d.settings())), 180)
        for ab, source, target in d.settings():
            self.assertEqual(source[0], target[0])
            self.assertNotIn(source, r.SENSORS)
            self.assertNotIn(target, r.SENSORS)
            self.assertEqual(len(set(ab) | set(d.candidates(ab))), 6)

    def test_disagreement_scope_and_local_alternative(self):
        one = d.DAY
        band = (1 << 34) - 1
        # Only T4 resolves every dispute for the peer, but it is poor overall.
        # RH_4 is perfect when A and B agree; local truth is the opposite.
        a, b, *c = r.SENSORS
        pair = (a, b)
        day = {
            a: 0,
            b: band,
            c[0]: one ^ band,
            c[1]: band,
            c[2]: one,
            c[3]: one,
            "T1": 0,
            "T5": one,
        }
        selected = d.choose([day] * 4, pair, "T1", "T5")
        self.assertEqual(selected["peer"], 1)
        self.assertEqual(selected["overall"], 2)
        self.assertEqual(selected["offset"], 2)
        self.assertEqual(selected["local"], 14)
        self.assertEqual(selected["type"], 5)
        self.assertEqual(d.held([day] * 4, pair, "T1"), (136, 416, [136, 0, 0, 0]))
        self.assertEqual(d.held([day] * 4, pair, "T5"), (136, 0, [0, 136, 136, 136]))
        different = day | {"T5": 0}
        changed = d.choose([different] * 4, pair, "T1", "T5")
        for arm in ["peer", "overall", "offset"]:
            self.assertEqual(selected[arm], changed[arm])
        self.assertNotEqual(selected["local"], changed["local"])
        unanimous = day | {b: 0}
        self.assertEqual(d.choose([unanimous] * 4, pair, "T1", "T5")["peer"], 15)
        self.assertEqual(d.held([unanimous] * 4, pair, "T1"), (0, 552, [0] * 4))

    def test_exact_ties_and_finite_change_bound(self):
        self.assertEqual(d.select([4, 0, 4, 4]), 13)
        self.assertEqual(d.credit(13, [2, 100, 1, 0]), 12)
        self.assertEqual(d.credit(15, [1, 2, 3, 4]), 30)
        self.assertEqual(d.bound(15, 15, 200), 0)
        self.assertEqual(d.bound(1, 2, 200), 2400)
        self.assertEqual(d.bound(7, 3, 200), 800)
        for m in range(1, 16):
            for n in range(1, 16):
                for outcome in range(16):
                    hits = [int(outcome >> j & 1) for j in range(4)]
                    self.assertLessEqual(
                        abs(d.credit(m, hits) - d.credit(n, hits)), d.bound(m, n, 1)
                    )
        for mask in (1, 2**72 + 2**70 + 31, d.DAY):
            self.assertEqual(d.shift(d.shift(mask)), mask)
            self.assertEqual(d.shift(mask).bit_count(), mask.bit_count())

    def test_development_only_against_independent_loop(self):
        daymap = r.load()
        dates = list(daymap)[:8]
        rows = d.block([daymap[t] for t in dates[:4]], [daymap[t] for t in dates[4:]])
        self.assertEqual(len(rows), 180)
        for a, pct in (
            ("peer", 65.460),
            ("overall", 65.802),
            ("offset", 65.538),
            ("local", 65.429),
            ("local_overall", 66.304),
            ("type", 66.064),
            ("oracle", 68.167),
        ):
            self.assertAlmostEqual(
                100 * sum(z["score"][a] for z in rows) / (len(rows) * 552 * 12),
                pct,
                places=3,
            )
        self.assertEqual(
            [sum(z["masks"][a].bit_count() > 1 for z in rows) for a in d.ARMS[:6]],
            [0, 0, 2, 6, 3, 144],
        )

    def test_all_decision_clauses(self):
        vals = dict(overall=95386, offset=95386, local=0, local_overall=0, type=0)
        dirs = [1] * 4
        self.assertEqual(d.verdict(vals, 10, dirs), (True, True))
        self.assertEqual(d.verdict(vals | dict(local=-1), 10, dirs), (True, False))
        self.assertEqual(
            d.verdict(vals | dict(overall=95385), 10, dirs), (False, False)
        )
        self.assertEqual(d.verdict(vals | dict(offset=95385), 10, dirs), (False, False))
        self.assertEqual(d.verdict(vals, 9, dirs), (False, False))
        self.assertEqual(d.verdict(vals, 10, [1, 1, 0, 1]), (False, False))

    def test_reproduce_all_masks_and_results(self):
        self.assertEqual(
            d.render().strip(), Path("evidence/dispute_sensor.json").read_text().strip()
        )
