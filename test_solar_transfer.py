import json
import unittest
from unittest.mock import patch
import solar_transfer as st
import plant_cases as pc


class Transport(unittest.TestCase):
    def test_split(self):
        source = st.source()
        self.assertEqual(
            json.loads(json.dumps(source)),
            json.loads((pc.ROOT / "plant_cases.json").read_text())["source"],
        )
        for site, n, tail in [("a", 124, 25), ("b", 89, 4)]:
            blocks = st.blocks(site)
            self.assertEqual(len(blocks), 8 + n)
            self.assertEqual(len({row[:-1] for b in blocks for row in b}), 45 * (n + 8))
            self.assertTrue(all(row[1] > 5 for b in blocks for row in b))
            self.assertEqual(len(st.rows(site)) - 45 * len(blocks), tail)
            d = st.apply(blocks[:8], source)
            self.assertEqual(sum(r["accept"] is True for r in d), 1)
            self.assertAlmostEqual(
                pc.summarize(d)["gain_vs_A_B_rate"][0],
                1.140928 if site == "a" else 0.417220,
                5,
            )

    def test_outcomes_hidden(self):
        b = st.blocks("a")[:8]
        source = st.source()
        alt = [
            [r if j < 12 else (*r[:-1], 10000 + j) for j, r in enumerate(t)] for t in b
        ]
        keys = ["a", "b", "peers", "selected", "accept", "x"]

        def actions(blocks):
            return [[r[k] for k in keys] for r in st.apply(blocks, source)]

        self.assertEqual(actions(b), actions(alt))

    def test_no_retraining_during_deletion(self):
        dev = st.apply(st.blocks("b")[:8], st.source())
        with patch.object(pc, "losses", side_effect=AssertionError):
            results = st.deletions(dev, st.source())
            self.assertEqual(len(results), 56)
            self.assertEqual(
                results[0],
                pc.contrasts(
                    [
                        (
                            r["gain"],
                            pc.choose(pc.describe(t), st.source()[1:])["accept"],
                        )
                        for r, t in zip(dev, st.blocks("b")[:8], strict=True)
                    ]
                ),
            )

    def test_both_required(self):
        self.assertFalse(st.passes([True, False]))
        self.assertFalse(st.passes([True]))
        self.assertTrue(st.passes([True, True]))
