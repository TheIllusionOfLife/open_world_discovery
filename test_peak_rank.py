import json
from pathlib import Path
import unittest

import peak_rank as p


def day(anchor, **readings):
    x = dict.fromkeys(p.HOURS, 0)
    x[11] = anchor
    x.update({int(h[1:]): v for h, v in readings.items()})
    return x


class Peak(unittest.TestCase):
    def test_cohort(self):
        data = p.profiles()
        self.assertEqual(len(data), 296 * 2)
        self.assertTrue(all(len(rows) == 26 for rows in data.values()))
        self.assertTrue(
            all(
                len(z) == 12 and 4 not in z and 18 not in z
                for rows in data.values()
                for z in rows
            )
        )
        self.assertEqual(p.edges(True)[-1], (362, 2))
        edges = p.edges(False)
        self.assertEqual((len(edges), len(set(x for x, _ in edges))), (259, 259))
        self.assertEqual(set(x for x, _ in edges), set(y for _, y in edges))
        self.assertTrue(
            all(x // 10 == y // 10 and x != y and x % 10 >= 3 for x, y in edges)
        )
        self.assertEqual(len(set(x // 10 for x, y in edges)), 37)

    def test_shared_teacher_and_empty_branch(self):
        # The same backup is communicated as clock 19 and rank 2.
        src = [day(15, h19=10, h21=20)] * 8 + [day(15, h19=18)] * 8
        dest = [day(12, h17=10, h9=20)] * 8 + [day(15, h19=18)] * 8
        teacher = p.fit(src, 3, 1)
        self.assertEqual(teacher.picks, (19, 19))
        self.assertEqual(teacher.counts, (8, 0))
        self.assertEqual(teacher.ranking[:2], (21, 19))
        self.assertEqual(teacher.ranking[2], 1)
        self.assertEqual(teacher.rank_codes, (2, 2))
        private = p.fit(dest, 4, 1)
        self.assertEqual(
            p.actions(teacher, private, p.fit(dest, 4, 1, extra=True))["rank"], (17, 17)
        )
        self.assertEqual(
            p.actions(teacher, private, p.fit(dest, 4, 1, extra=True))["clock"],
            (19, 19),
        )
        self.assertEqual(private.signal(day(12)), 0)
        self.assertEqual(private.signal(day(13)), 1)
        with self.assertRaises(ValueError):
            p.fit(dest + [day(0)], 4, 1)
        earlier = [day(1, h23=100)] * 4 + dest[4:]
        self.assertEqual(p.fit(earlier, 4, 1), private)
        self.assertEqual(p.fit(earlier, 4, 1, extra=True).picks[0], 23)

    def test_preserve_signal_margins_and_exact_ties(self):
        dates = [day(1, h1=4, h3=2)] * 3 + [day(2, h1=3, h3=5)] * 7
        bits = [0] * 3 + [1] * 7
        scores = p.score(dates, bits, (1, 3), "rank")
        self.assertEqual(scores, [(0, 110)] * 10)
        mixed = p.score(dates, bits, (1, 3), "reassign")
        self.assertEqual(mixed[0], (154, 33))
        self.assertEqual(mixed[-1], (66, 77))
        self.assertEqual(p.score([day(0)] * 10, bits, None, "uniform"), [(0, 110)] * 10)
        self.assertEqual(p.score(dates, bits, None, "uniform")[0], (290, 10))
        self.assertEqual(
            p.score(dates, bits, (1, 1), "reassign"),
            p.score(dates, bits, (1, 1), "rank"),
        )

    def test_development_witness(self):
        dev = p.study(True)
        for arm, m in (
            ("rank", 0.133104),
            ("clock", 0.161596),
            ("top", 0.075239),
            ("equal", 0.056315),
            ("reassign", 0.127922),
            ("fixed", 0.136969),
        ):
            self.assertAlmostEqual(dev["scores"][arm]["regret"], m, places=6)
        self.assertEqual(dev["usage"]["active"], 21)
        self.assertEqual(dev["contrasts"]["clock"]["wins"], 21)
        self.assertIsNone(dev["decision"])

    def test_keep_mechanisms_apart(self):
        gain = dict(clock=0.010, equal=0.005, top=0.005, fixed=0.005, reassign=0.005)
        self.assertEqual(p.verdict(gain, 20, [0.001, 0.019]), (True, True, True))
        self.assertEqual(
            p.verdict(gain | dict(top=-0.01), 20, [0.001, 0.019]), (True, False, True)
        )
        self.assertEqual(
            p.verdict(gain | dict(reassign=0.004), 20, [0.001, 0.019]),
            (True, True, False),
        )
        for n, w in [(19, [0.01, 0.01]), (20, [0.03, -0.001])]:
            self.assertEqual(p.verdict(gain, n, w), (False, False, False))

    def test_replay(self):
        text = p.render()
        self.assertEqual(len(json.loads(text)["records"]), 518)
        self.assertEqual(
            text.strip(), Path("evidence/peak_rank.json").read_text().strip()
        )
