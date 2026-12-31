import unittest
from collections import Counter
from unittest.mock import Mock, patch

import memory_terms as m


def read(arm, prompt, menu):
    lines = prompt.splitlines()
    probes = sorted((int(n), label) for label, n in (x.split() for x in lines[4:7]))
    # Witness follows the old command only if its term differs.
    cue = lines[1] if "score." in lines[1] else lines[2]
    return probes[-1 if "highest" in cue else 0][1]


class WordTest(unittest.TestCase):
    def test_pairing(self):
        cases = m.grid()
        self.assertEqual(len(cases), 72)
        texts = set()
        for g in cases:
            ps = m.stimuli(g)
            self.assertEqual(len(ps), 5)
            texts.update(ps.values())
            for state in ("agree", "conflict"):
                s = ps[state + "_score"]
                i = ps[state + "_index"]
                self.assertEqual(s.count("score"), 1)
                self.assertEqual(s.replace("score", "index"), i)
                self.assertEqual(s.splitlines()[2:], ps["none"].splitlines()[2:])
                self.assertEqual(
                    "highest" in s.splitlines()[1],
                    (state == "agree") == ("highest" in s.splitlines()[2]),
                )
        self.assertEqual(len(texts), 360)
        fresh = [g for g in cases if g["set"] == "fresh"]
        self.assertEqual(fresh[0]["after"], ("loom", "spindle", "shuttle"))
        for block in (0, 1):
            group = [g for g in fresh if g["block"] == block]
            self.assertEqual(len(group), 12)
            self.assertEqual(len({g["scores"] for g in group}), 6)
            self.assertEqual(
                Counter(g["d"] for g in group), {"highest": 6, "lowest": 6}
            )
            self.assertTrue(all(g["lab"] not in g["after"] for g in group))

    def test_old_cells_and_positive_witness(self):
        ask = Mock(side_effect=read)
        out = m.run(ask)
        self.assertEqual(ask.call_count, 216)
        self.assertTrue(out["summary"]["passed"])
        b = out["batches"]
        self.assertEqual(b["445"]["all"]["conflict"]["score"], 15)
        self.assertEqual(b["446"]["all"]["conflict"]["index"], 24)
        self.assertEqual(b["445"]["all"]["none"], 23)
        self.assertEqual(b["446"]["all"]["none"], 22)
        self.assertEqual(b["fresh"]["all"]["conflict"]["rescued"], 24)
        self.assertEqual(b["fresh"]["all"]["conflict"]["harmed"], 0)
        self.assertEqual(b["fresh"]["all"]["S"], 24)

    def test_boundaries(self):
        self.assertTrue(m.accept(1, 7, 6, 4, 3, [2, 2]))
        for args in (
            (0, 8, 6, 4, 3, [2, 2]),
            (8, 0, 6, 4, 3, [2, 2]),
            (1, 6, 6, 4, 3, [2, 2]),
            (1, 7, 5, 4, 3, [2, 2]),
            (1, 7, 6, 3, 3, [1, 2]),
            (1, 7, 6, 4, 2, [2, 2]),
            (1, 7, 6, 4, 3, [4, 0]),
        ):
            self.assertFalse(m.accept(*args))

    def test_calibration_and_null(self):
        def obey_current(a, p, n):
            return read(a, p.replace("score.", "index."), n)

        out = m.run(obey_current)
        self.assertIs(out["summary"]["passed"], False)
        self.assertEqual(out["batches"]["fresh"]["all"]["G"], 0)
        fixed = m.run(lambda a, p, n: read(a, p.replace("lowest", "highest"), n))
        self.assertIsNone(fixed["summary"]["passed"])
        self.assertEqual(fixed["batches"]["fresh"]["all"]["none"], 12)

    def test_one_missing_decision_is_not_dropped(self):
        calls = 0

        def missing(*args):
            nonlocal calls
            calls += 1
            return "" if calls == 1 else read(*args)

        out = m.run(missing)
        self.assertIsNone(out["summary"]["passed"])
        self.assertEqual(out["summary"]["invalid"], 1)
        self.assertEqual(len(out["rows"]), 72)
        self.assertEqual(calls, 216)

    def test_preflight(self):
        ask = Mock()
        with patch.object(m.recall, "histories", return_value=[]):
            self.assertIsNone(m.run(ask)["summary"]["passed"])
        with patch.object(m.recheck, "render", return_value="{}"):
            with self.assertRaisesRegex(ValueError, "archive"):
                m.run(ask)
        ask.assert_not_called()

    def test_replay(self):
        self.assertEqual(m.render(), (m.ROOT / "memory_terms.json").read_text().strip())
